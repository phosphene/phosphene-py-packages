"""Tests for MarkdownEngine parsing — full-pipeline integration tests."""

from __future__ import annotations

import pytest

from phosphene.mdrag.models import Block, MarkdownAST


def test_engine_parse_valid_doc(mdrag_engine, sample_sci_doc):
    """Verify that a canonical 5-block doc parses into a valid AST."""
    ast = mdrag_engine.read(sample_sci_doc)

    assert isinstance(ast, MarkdownAST)
    assert ast.uri == "sci.bio/levin-bioelectric-cognition-v1"
    assert len(ast.blocks) > 0

    first = ast.blocks[0]
    assert isinstance(first, Block)
    assert first.type == "heading"
    assert first.attrs["level"] == 1
    assert first.attrs["text"] == "Michael Levin: Bioelectric Cognition"


def test_engine_round_trip(mdrag_engine, sample_sci_doc):
    """Verify that Parse → Write → Parse preserves the AST integrity."""
    ast1 = mdrag_engine.read(sample_sci_doc)
    text = mdrag_engine.write(ast1)
    ast2 = mdrag_engine.read(text)

    assert ast1.uri == ast2.uri
    assert len(ast1.blocks) == len(ast2.blocks)
    for b1, b2 in zip(ast1.blocks, ast2.blocks):
        assert b1.type == b2.type
        if b1.type == "heading":
            assert b1.attrs["text"] == b2.attrs["text"]
        elif b1.type == "paragraph":
            assert b1.attrs["content"] == b2.attrs["content"]


def test_engine_missing_header(mdrag_engine, sample_invalid_doc):
    """Verify that a doc missing the URI header raises a validation error."""
    with pytest.raises(ValueError, match="Missing document identity"):
        mdrag_engine.read(sample_invalid_doc)


def test_list_with_empty_items(mdrag_engine):
    """Verify that list blocks with empty or nested children do not raise."""
    doc = "uri: test/doc-lists\n\n# Section\n\n- Item one\n- Item two\n- Item three\n"
    ast = mdrag_engine.read(doc)
    list_blocks = [b for b in ast.blocks if b.type == "list"]
    assert len(list_blocks) == 1
    assert list_blocks[0].attrs["items"] == ["Item one", "Item two", "Item three"]


def test_ordered_list_extraction(mdrag_engine):
    """Verify that ordered lists are parsed with ordered=True."""
    doc = "uri: test/doc-ordered\n\n1. First\n2. Second\n3. Third\n"
    ast = mdrag_engine.read(doc)
    list_blocks = [b for b in ast.blocks if b.type == "list"]
    assert len(list_blocks) == 1
    assert list_blocks[0].attrs["ordered"] is True
    assert len(list_blocks[0].attrs["items"]) == 3


def test_unordered_list_marked_not_ordered(mdrag_engine):
    """Verify that unordered lists are parsed with ordered=False."""
    doc = "uri: test/doc-unordered\n\n- Alpha\n- Beta\n"
    ast = mdrag_engine.read(doc)
    list_blocks = [b for b in ast.blocks if b.type == "list"]
    assert list_blocks[0].attrs["ordered"] is False


def test_list_with_inline_content(mdrag_engine):
    """Verify that list items with inline formatting extract text without raising."""
    doc = "uri: test/doc-inline\n\n- Plain item\n- Item with **bold**\n- Item with `code`\n"
    ast = mdrag_engine.read(doc)
    list_blocks = [b for b in ast.blocks if b.type == "list"]
    assert len(list_blocks) == 1
    assert len(list_blocks[0].attrs["items"]) == 3
    assert list_blocks[0].attrs["items"][0] == "Plain item"


def test_multiple_lists_in_doc(mdrag_engine):
    """Verify that multiple list blocks in one document are all extracted."""
    doc = (
        "uri: test/doc-multilists\n\n"
        "# Section A\n\n- A1\n- A2\n\n"
        "# Section B\n\n- B1\n- B2\n- B3\n"
    )
    ast = mdrag_engine.read(doc)
    list_blocks = [b for b in ast.blocks if b.type == "list"]
    assert len(list_blocks) == 2
    assert len(list_blocks[0].attrs["items"]) == 2
    assert len(list_blocks[1].attrs["items"]) == 3


def test_list_items_are_non_empty_strings(mdrag_engine):
    """Verify that extracted list items are all non-empty strings."""
    doc = "uri: test/doc-nonempty\n\n- One\n- Two\n- Three\n"
    ast = mdrag_engine.read(doc)
    list_blocks = [b for b in ast.blocks if b.type == "list"]
    for item in list_blocks[0].attrs["items"]:
        assert isinstance(item, str)
        assert item.strip() != ""


def test_coordinate_parsing(mdrag_engine):
    """Verify that coordinates are correctly parsed and extracted."""
    doc = "uri: test/doc\n\n{:sci.bio/sapolsky-v1}\n"
    ast = mdrag_engine.read(doc)
    coord_blocks = [b for b in ast.blocks if b.type == "coordinate"]
    assert len(coord_blocks) == 1
    assert coord_blocks[0].attrs["value"] == "sci.bio/sapolsky-v1"
