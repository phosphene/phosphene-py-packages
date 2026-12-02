"""Tests for ListExtractor — isolated token-level tests.

List item children are their own reasoning domain (spec Q1: None policy).
These tests enumerate the known child shapes including the empty-children
case that caused the historic list index out of range bug.
"""

from __future__ import annotations

import pytest

from phosphene.mdrag.block_rules import ListExtractor
from phosphene.mdrag.models import Block


@pytest.fixture()
def extractor() -> ListExtractor:
    """A fresh ListExtractor for each test."""
    return ListExtractor()


def _list_token(items: list[str], ordered: bool = False) -> dict:
    """Constructs a mistune list token from a list of plain-text item strings."""
    return {
        "type": "list",
        "attrs": {"ordered": ordered},
        "children": [
            {
                "type": "list_item",
                "children": [
                    {
                        "type": "paragraph",
                        "children": [{"type": "text", "raw": item}],
                    }
                ],
            }
            for item in items
        ],
    }


def _empty_item() -> dict:
    """Constructs a list_item token with empty children (the historic bug case)."""
    return {"type": "list_item", "children": []}


class TestListExtractorHandles:
    """Tests for ListExtractor.handles and can_handle contract."""

    def test_handles_list_type(self, extractor: ListExtractor) -> None:
        """List type is in the handled set."""
        assert "list" in extractor.handles

    def test_can_handle_list_token(self, extractor: ListExtractor) -> None:
        """can_handle returns True for list tokens."""
        assert extractor.can_handle({"type": "list"}) is True

    def test_cannot_handle_paragraph_token(self, extractor: ListExtractor) -> None:
        """can_handle returns False for paragraph tokens."""
        assert extractor.can_handle({"type": "paragraph"}) is False


class TestListExtractorExtract:
    """Tests for standard list extraction behaviour."""

    def test_returns_block_with_list_type(self, extractor: ListExtractor) -> None:
        """Extract returns a Block with type='list'."""
        result = extractor.extract(_list_token(["A", "B"]))
        assert isinstance(result, Block)
        assert result.type == "list"

    def test_extracts_items(self, extractor: ListExtractor) -> None:
        """Extract produces the correct number of items in attrs['items']."""
        result = extractor.extract(_list_token(["Alpha", "Beta", "Gamma"]))
        assert result is not None
        assert len(result.attrs["items"]) == 3

    def test_item_text_correct(self, extractor: ListExtractor) -> None:
        """Extracted item strings match the source text."""
        result = extractor.extract(_list_token(["First", "Second"]))
        assert result is not None
        assert "First" in result.attrs["items"]
        assert "Second" in result.attrs["items"]

    def test_unordered_flag(self, extractor: ListExtractor) -> None:
        """Unordered lists have attrs['ordered'] == False."""
        result = extractor.extract(_list_token(["A"], ordered=False))
        assert result is not None
        assert result.attrs["ordered"] is False

    def test_ordered_flag(self, extractor: ListExtractor) -> None:
        """Ordered lists have attrs['ordered'] == True."""
        result = extractor.extract(_list_token(["A"], ordered=True))
        assert result is not None
        assert result.attrs["ordered"] is True


class TestListExtractorEmptyChildren:
    """Tests for Q1 policy: empty or malformed list item children are skipped silently."""

    def test_empty_item_children_skipped(self, extractor: ListExtractor) -> None:
        """Items with no extractable text are silently skipped per Q1 (None policy)."""
        token = {
            "type": "list",
            "attrs": {"ordered": False},
            "children": [_empty_item(), _empty_item()],
        }
        result = extractor.extract(token)
        assert result is not None
        assert result.attrs["items"] == []

    def test_mixed_empty_and_valid_items(self, extractor: ListExtractor) -> None:
        """Valid items are extracted; empty items are skipped without affecting valid ones."""
        token = {
            "type": "list",
            "attrs": {"ordered": False},
            "children": [
                _empty_item(),
                _list_token(["Real item"])["children"][0],
                _empty_item(),
            ],
        }
        result = extractor.extract(token)
        assert result is not None
        assert len(result.attrs["items"]) == 1

    def test_empty_list_children_returns_empty_list_block(
        self, extractor: ListExtractor
    ) -> None:
        """A list with no children yields a Block with an empty items list."""
        token = {"type": "list", "attrs": {"ordered": False}, "children": []}
        result = extractor.extract(token)
        assert result is not None
        assert result.attrs["items"] == []

    def test_returns_none_when_attrs_missing(self, extractor: ListExtractor) -> None:
        """Extract returns None when the token has no attrs dict."""
        token = {"type": "list", "children": []}
        assert extractor.extract(token) is None

    def test_never_raises_on_malformed_token(self, extractor: ListExtractor) -> None:
        """Extract never raises — malformed tokens produce None."""
        assert extractor.extract({}) is None
        assert extractor.extract({"type": "list"}) is None
