"""Tree-Zipper Abstraction for Markdown AST manipulation (Huet Zipper).

Provides a pure functional cursor over hierarchical Markdown ASTs and document structures:
- Wraps immutable navigation (down, up, left, right).
- Locates target nodes by Hickey namespaced coordinate (:statement/id, :close-read/id, etc.)
  or by arbitrary unary predicate.
- Modifies or replaces target subtrees in isolation.
- Reconstructs the complete root AST immutably (monotonic enhancement).
- Operates strictly under the Open-World Assumption (OWA): non-matching nodes
  and unmodeled metadata pass through undisturbed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class Path:
    """Represents the context surrounding a focused node in a tree zipper (Huet).

    - left: siblings to the left (in reverse order, closest first)
    - parent: parent Path
    - right: siblings to the right
    - parent_node: the parent AST node dict (without current children)
    """

    left: tuple[Any, ...]
    parent: Path | None
    right: tuple[Any, ...]
    parent_node: dict[str, Any] | list[Any]


@dataclass(frozen=True)
class TreeZipper:
    """Pure functional cursor over an immutable AST (Huet Zipper)."""

    node: Any
    path: Path | None = None

    @classmethod
    def from_root(cls, root: Any) -> TreeZipper:
        """Create a zipper focused on the root node."""
        return cls(node=root, path=None)

    def is_branch(self) -> bool:
        """Returns True if the focused node can have children."""
        if isinstance(self.node, dict):
            return "content" in self.node or "children" in self.node
        if isinstance(self.node, list):
            return True
        return False

    def children(self) -> list[Any]:
        """Returns children of the focused node."""
        if isinstance(self.node, dict):
            return list(self.node.get("content") or self.node.get("children") or [])
        if isinstance(self.node, list):
            return list(self.node)
        return []

    def down(self) -> TreeZipper | None:
        """Moves cursor down to the first child of the focused branch node."""
        if not self.is_branch():
            return None
        cs = self.children()
        if not cs:
            return None
        new_path = Path(
            left=(),
            parent=self.path,
            right=tuple(cs[1:]),
            parent_node=self.node,
        )
        return TreeZipper(node=cs[0], path=new_path)

    def up(self) -> TreeZipper | None:
        """Moves cursor up to the parent node, reconstructing the branch."""
        if self.path is None:
            return None
        p = self.path
        reconstructed_children = list(reversed(p.left)) + [self.node] + list(p.right)

        if isinstance(p.parent_node, dict):
            child_key = "content" if "content" in p.parent_node else "children"
            new_parent = dict(p.parent_node)
            new_parent[child_key] = reconstructed_children
            return TreeZipper(node=new_parent, path=p.parent)

        if isinstance(p.parent_node, list):
            return TreeZipper(node=reconstructed_children, path=p.parent)

        return None

    def right(self) -> TreeZipper | None:
        """Moves cursor right to the next sibling."""
        if self.path is None or not self.path.right:
            return None
        p = self.path
        new_node = p.right[0]
        new_path = Path(
            left=(self.node,) + p.left,
            parent=p.parent,
            right=p.right[1:],
            parent_node=p.parent_node,
        )
        return TreeZipper(node=new_node, path=new_path)

    def left(self) -> TreeZipper | None:
        """Moves cursor left to the previous sibling."""
        if self.path is None or not self.path.left:
            return None
        p = self.path
        new_node = p.left[0]
        new_path = Path(
            left=p.left[1:],
            parent=p.parent,
            right=(self.node,) + p.right,
            parent_node=p.parent_node,
        )
        return TreeZipper(node=new_node, path=new_path)

    def root(self) -> Any:
        """Zips all the way up and returns the complete reconstructed root AST."""
        curr = self
        while curr.path is not None:
            up_z = curr.up()
            if up_z is None:
                break
            curr = up_z
        return curr.node

    def replace(self, new_node: Any) -> TreeZipper:
        """Replaces the focused node with new_node."""
        return TreeZipper(node=new_node, path=self.path)

    def edit(self, fn: Callable[[Any], Any], *args: Any) -> TreeZipper:
        """Applies fn to the focused node and replaces it."""
        return self.replace(fn(self.node, *args))

    def next(self) -> TreeZipper | None:
        """Moves to the next node in depth-first preorder traversal."""
        # 1. Try to go down
        if self.is_branch() and self.children():
            down_z = self.down()
            if down_z:
                return down_z
        # 2. Try to go right
        right_z = self.right()
        if right_z:
            return right_z
        # 3. Walk up until we can go right
        curr = self
        while curr.path is not None:
            up_z = curr.up()
            if up_z is None:
                return None
            right_up = up_z.right()
            if right_up:
                return right_up
            curr = up_z
        return None


def extract_node_coordinate(node: Any) -> str | None:
    """Extracts a Hickey namespaced coordinate from an AST node dict if present."""
    if isinstance(node, dict):
        for k in (
            "statement/id",
            ":statement/id",
            "close-read/id",
            ":close-read/id",
            "chiasm/id",
            ":chiasm/id",
            "model/id",
            ":model/id",
            "coordinate",
            "id",
        ):
            if k in node and isinstance(node[k], str):
                return node[k]
        attrs = node.get("attrs")
        if isinstance(attrs, dict):
            for k in ("id", "coordinate"):
                if k in attrs and isinstance(attrs[k], str):
                    return attrs[k]
    return None


def find_node_zipper(
    loc_or_root: TreeZipper | Any,
    pred: Callable[[Any], bool],
) -> TreeZipper | None:
    """Depth-first preorder search using zipper: returns a cursor focused on the first

    node satisfying pred(node), or None if not found.
    Accepts either an active TreeZipper or a root AST node.
    """
    z: TreeZipper | None = (
        loc_or_root if isinstance(loc_or_root, TreeZipper) else TreeZipper.from_root(loc_or_root)
    )
    while z is not None:
        if pred(z.node):
            return z
        z = z.next()
    return None


def query_all_nodes(
    loc_or_root: TreeZipper | Any,
    pred: Callable[[Any], bool],
) -> list[Any]:
    """Walks the zipper depth-first preorder and accumulates all nodes satisfying pred."""
    z: TreeZipper | None = (
        loc_or_root if isinstance(loc_or_root, TreeZipper) else TreeZipper.from_root(loc_or_root)
    )
    acc: list[Any] = []
    while z is not None:
        if pred(z.node):
            acc.append(z.node)
        z = z.next()
    return acc


def update_node(
    root: Any,
    pred: Callable[[Any], bool],
    fn: Callable[[Any], Any],
) -> Any:
    """Surgically updates the first node matching pred using fn(node) and unzips back to root.

    Preserves 100% of surrounding AST hierarchy, siblings, and unmodeled metadata.
    If pred matches nothing, returns root unmodified (OWA safe).
    """
    z = find_node_zipper(root, pred)
    if z is None:
        return root
    return z.edit(fn).root()


def replace_node(
    root: Any,
    pred: Callable[[Any], bool],
    new_node: Any,
) -> Any:
    """Surgically replaces the first node matching pred with new_node and unzips back to root.

    If pred matches nothing, returns root unmodified.
    """
    z = find_node_zipper(root, pred)
    if z is None:
        return root
    return z.replace(new_node).root()


def find_coordinate_zipper(
    root: Any, target_coordinate: str
) -> TreeZipper | None:
    """Traverses the AST using a zipper and returns a cursor focused on target_coordinate."""
    return find_node_zipper(root, lambda n: extract_node_coordinate(n) == target_coordinate)


def replace_ast_subtree(
    root: Any, target_coordinate: str, new_node: Any
) -> Any:
    """Pure functional transformation: finds target_coordinate, replaces its subtree via zipper,

    and returns the fully reconstructed root AST. Preserves 100% of the surrounding tree.
    """
    return replace_node(
        root, lambda n: extract_node_coordinate(n) == target_coordinate, new_node
    )


def update_ast_subtree(
    root: Any, target_coordinate: str, fn: Callable[[Any], Any]
) -> Any:
    """Pure functional transformation: finds target_coordinate, updates it via fn, and returns root."""
    return update_node(
        root, lambda n: extract_node_coordinate(n) == target_coordinate, fn
    )
