"""Tier 3: Bidirectional Conformance & Lossless Round-Trip Lens (T-STZ-03, T-STZ-07) in Python.

Adheres to :research.epistemic-architecture/problem-space-v3 Tension V:
- parse_document maps Markdown text -> open-world conformed AST.
- unform_document maps conformed AST back to canonical Markdown text.
- Round-trip Invariant: unform_document(parse_document(text)) == text (exact byte-for-byte).
- Monotonic Mutation Invariant: When an AST subtree is modified via the zipper cursor,
  unform_document updates the modified coordinate logic block while preserving surrounding
  unmodeled prose, comments, and whitespace verbatim.
"""

from __future__ import annotations

from typing import Any
from phosphene.stanza.grammar import parse_document


def unform_node(node: dict[str, Any]) -> str:
    """Transforms an AST node back into its concrete surface Markdown text."""
    node_type = node.get("ast/type")

    if node_type == ":ast/utterance":
        return node.get("token/raw", "")

    if node_type == ":ast/stanza":
        raw_snippet = node.get("stanza/raw-snippet")
        if raw_snippet is not None:
            orig_edn = node.get("stanza/original-edn-raw")
            curr_edn = node.get("logic/edn-raw")

            if orig_edn is None or orig_edn == curr_edn:
                return raw_snippet

            prefix = node.get("stanza/prefix-raw", "")
            stanza_type = node.get("stanza/type")
            default_fence = "clojure:logic/statement"
            if stanza_type == ":boundary":
                default_fence = "clojure:logic/boundary"
            elif stanza_type == ":chiasm":
                default_fence = "clojure:logic/chiasm"
            elif stanza_type == ":model-standup":
                default_fence = "clojure:logic/model-standup"

            fence_info = node.get("stanza/fence-info") or default_fence
            formatted_edn = curr_edn if curr_edn.endswith("\n") else f"{curr_edn}\n"
            return f"{prefix}```{fence_info}\n{formatted_edn}```\n"

        level = node.get("ast.node/level", 3)
        heading = node.get("ast.node/heading", "")
        hashes = "#" * level
        return f"{hashes} {heading}\n"

    if node_type == ":ast/logic-block":
        return node.get("logic/raw", "")

    return ""


def unform_document(ast: dict[str, Any]) -> str:
    """Pure function: transforms an open-world AST back into canonical Markdown text.

    Satisfies the Round-Trip Preservation guarantee:
    unform_document(parse_document(text)) == text.
    """
    orig_fm_raw = ast.get("frontmatter/raw", "")
    orig_metadata = ast.get("frontmatter/original-metadata", {})
    curr_metadata = ast.get("metadata", {})

    if orig_fm_raw and orig_metadata == curr_metadata:
        fm_str = orig_fm_raw
    elif curr_metadata:
        lines = []
        for k, v in curr_metadata.items():
            if isinstance(v, list):
                rendered_list = ", ".join(f'"{x}"' if isinstance(x, str) else str(x) for x in v)
                lines.append(f"{k}: [{rendered_list}]")
            else:
                lines.append(f"{k}: {v}")
        fm_str = "---\n" + "\n".join(lines) + "\n---\n"
    else:
        fm_str = ""

    content = ast.get("content") or ast.get("ast.node/content") or []
    body_str = "".join(unform_node(n) for n in content)

    return f"{fm_str}{body_str}"
