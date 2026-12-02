"""Tests for pure functional tree-zipper abstraction in phosphene.stanza."""

from __future__ import annotations

import pytest

from phosphene.stanza.zipper import (
    TreeZipper,
    find_coordinate_zipper,
    find_node_zipper,
    query_all_nodes,
    replace_ast_subtree,
    replace_node,
    update_ast_subtree,
    update_node,
)


@pytest.fixture
def sample_ast() -> dict:
    return {
        "type": "doc",
        "content": [
            {
                "type": "heading",
                "level": 1,
                "content": [{"type": "text", "text": "Bioenergetics Dossier"}],
            },
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": "Introductory expository prose."}],
            },
            {
                "type": "section",
                "attrs": {"id": ":sec.analysis"},
                "content": [
                    {
                        "type": "logic/statement",
                        ":statement/id": ":stmt.bio/atp-flux",
                        "statement/kind": ":epistemic/generalization",
                        "prose": "Metabolic scaling constraint.",
                        "antecedents": [":obs.bio/surface-area"],
                    },
                    {
                        "type": "logic/chiasm",
                        ":chiasm/id": ":chiasm.generic/example",
                        "coupling_scale": "Cellular",
                        "custom_key": "Preserved under OWA",
                    },
                ],
            },
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": "Concluding remarks."}],
            },
        ],
    }


def test_zipper_basic_navigation_and_reconstruction(sample_ast: dict) -> None:
    """Verifies down, right, up, and root reconstruction match original tree."""
    z = TreeZipper.from_root(sample_ast)
    assert z.node["type"] == "doc"

    # Go down to first child (heading)
    down_z = z.down()
    assert down_z is not None
    assert down_z.node["type"] == "heading"

    # Go right to second child (paragraph)
    p_z = down_z.right()
    assert p_z is not None
    assert p_z.node["type"] == "paragraph"

    # Go right to third child (section)
    sec_z = p_z.right()
    assert sec_z is not None
    assert sec_z.node["type"] == "section"

    # Zip back up to root
    reconstructed = sec_z.root()
    assert reconstructed == sample_ast


def test_find_coordinate_zipper(sample_ast: dict) -> None:
    """Verifies depth-first zipper search locates targeted Hickey coordinate."""
    stmt_z = find_coordinate_zipper(sample_ast, ":stmt.bio/atp-flux")
    assert stmt_z is not None
    assert stmt_z.node[":statement/id"] == ":stmt.bio/atp-flux"
    assert stmt_z.node["prose"] == "Metabolic scaling constraint."

    # Test not found
    missing_z = find_coordinate_zipper(sample_ast, ":stmt.missing/none")
    assert missing_z is None


def test_find_node_zipper_arbitrary_predicate(sample_ast: dict) -> None:
    """Verifies locating nodes by arbitrary structural and content predicates."""
    # Find level 1 heading
    h_z = find_node_zipper(
        sample_ast, lambda n: isinstance(n, dict) and n.get("type") == "heading" and n.get("level") == 1
    )
    assert h_z is not None
    assert h_z.node["type"] == "heading"
    assert h_z.node["level"] == 1

    # Find section with specific attribute
    sec_z = find_node_zipper(
        sample_ast,
        lambda n: isinstance(n, dict) and n.get("attrs", {}).get("id") == ":sec.analysis",
    )
    assert sec_z is not None
    assert sec_z.node["type"] == "section"

    # Predicate that matches nothing returns None
    assert (
        find_node_zipper(
            sample_ast, lambda n: isinstance(n, dict) and n.get("type") == "blockquote"
        )
        is None
    )


def test_query_all_nodes(sample_ast: dict) -> None:
    """Verifies accumulating all matching nodes across document depth."""
    paragraphs = query_all_nodes(
        sample_ast, lambda n: isinstance(n, dict) and n.get("type") == "paragraph"
    )
    assert len(paragraphs) == 2
    assert paragraphs[0]["content"][0]["text"] == "Introductory expository prose."
    assert paragraphs[1]["content"][0]["text"] == "Concluding remarks."

    # Query all logic blocks
    logic_nodes = query_all_nodes(
        sample_ast,
        lambda n: isinstance(n, dict) and str(n.get("type", "")).startswith("logic/"),
    )
    assert len(logic_nodes) == 2
    types = {n["type"] for n in logic_nodes}
    assert types == {"logic/statement", "logic/chiasm"}


def test_update_node_arbitrary_predicate(sample_ast: dict) -> None:
    """Verifies surgical mutation of a node located by arbitrary predicate."""
    def mark_reviewed(node: dict) -> dict:
        d = dict(node)
        d["reviewed"] = True
        return d

    # Target first paragraph
    updated_ast = update_node(
        sample_ast,
        lambda n: isinstance(n, dict) and n.get("type") == "paragraph",
        mark_reviewed,
    )
    # First paragraph updated
    assert updated_ast["content"][1]["reviewed"] is True
    # Second paragraph untouched
    assert "reviewed" not in updated_ast["content"][3]
    # Rest of tree intact
    assert updated_ast["content"][0]["type"] == "heading"


def test_replace_node_arbitrary_predicate(sample_ast: dict) -> None:
    """Verifies constant replacement of a node located by arbitrary predicate."""
    new_heading = {
        "type": "heading",
        "level": 1,
        "content": [{"type": "text", "text": "Updated Bioenergetics"}],
    }

    updated_ast = replace_node(
        sample_ast,
        lambda n: isinstance(n, dict) and n.get("type") == "heading" and n.get("level") == 1,
        new_heading,
    )
    assert updated_ast["content"][0]["content"][0]["text"] == "Updated Bioenergetics"
    # Sibling paragraphs untouched
    assert updated_ast["content"][1]["content"][0]["text"] == "Introductory expository prose."


def test_replace_ast_subtree_monotonic(sample_ast: dict) -> None:
    """Verifies that replacing a focused subtree upgrades target node while preserving all surroundings."""
    enriched_node = {
        "type": "logic/statement",
        ":statement/id": ":stmt.bio/atp-flux",
        "statement/kind": ":epistemic/generalization",
        "prose": "Metabolic rate scales sublinearly with respiratory surface area.",
        "antecedents": [":obs.bio/surface-area"],
        "grounding": ["Lane (2015), pp. 50-51"],
    }

    updated_ast = replace_ast_subtree(sample_ast, ":stmt.bio/atp-flux", enriched_node)

    # Check updated node
    stmt_z = find_coordinate_zipper(updated_ast, ":stmt.bio/atp-flux")
    assert stmt_z is not None
    assert stmt_z.node["prose"] == "Metabolic rate scales sublinearly with respiratory surface area."
    assert stmt_z.node["grounding"] == ["Lane (2015), pp. 50-51"]

    # Check that headings, preceding paragraphs, sibling chiasms, and trailing paragraphs are untouched
    assert updated_ast["content"][0]["content"][0]["text"] == "Bioenergetics Dossier"
    assert updated_ast["content"][1]["content"][0]["text"] == "Introductory expository prose."
    assert updated_ast["content"][2]["content"][1]["custom_key"] == "Preserved under OWA"
    assert updated_ast["content"][3]["content"][0]["text"] == "Concluding remarks."


def test_update_ast_subtree_functional(sample_ast: dict) -> None:
    """Verifies functional editing via (f node)."""
    def add_hardened_status(node: dict) -> dict:
        d = dict(node)
        d["status"] = ":hardened"
        return d

    updated_ast = update_ast_subtree(sample_ast, ":stmt.bio/atp-flux", add_hardened_status)
    stmt_z = find_coordinate_zipper(updated_ast, ":stmt.bio/atp-flux")
    assert stmt_z is not None
    assert stmt_z.node["status"] == ":hardened"
    assert stmt_z.node[":statement/id"] == ":stmt.bio/atp-flux"


def test_update_and_replace_noop_when_unmatched(sample_ast: dict) -> None:
    """Verifies that unmatched predicate returns root completely unaltered (OWA safe)."""
    res1 = update_node(sample_ast, lambda n: False, lambda n: n)
    assert res1 == sample_ast

    res2 = replace_node(sample_ast, lambda n: False, {"type": "dummy"})
    assert res2 == sample_ast
