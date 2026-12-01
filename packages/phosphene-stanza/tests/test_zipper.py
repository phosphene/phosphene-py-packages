"""Tests for pure functional tree-zipper abstraction in phosphene.stanza."""

from __future__ import annotations

import pytest

from phosphene.stanza.zipper import (
    TreeZipper,
    find_coordinate_zipper,
    replace_ast_subtree,
    update_ast_subtree,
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
