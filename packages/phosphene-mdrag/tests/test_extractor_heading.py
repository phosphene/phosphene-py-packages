"""Tests for HeadingExtractor — isolated token-level tests."""

from __future__ import annotations

import pytest

from phosphene.mdrag.block_rules import HeadingExtractor
from phosphene.mdrag.models import Block


@pytest.fixture()
def extractor() -> HeadingExtractor:
    """A fresh HeadingExtractor for each test."""
    return HeadingExtractor()


def _heading_token(level: int, text: str) -> dict:
    """Constructs a minimal mistune heading token."""
    return {
        "type": "heading",
        "attrs": {"level": level},
        "children": [{"type": "text", "raw": text}],
    }


class TestHeadingExtractorHandles:
    """Tests for HeadingExtractor.handles and can_handle contract."""

    def test_handles_heading_type(self, extractor: HeadingExtractor) -> None:
        """Heading type is in the handled set."""
        assert "heading" in extractor.handles

    def test_can_handle_heading_token(self, extractor: HeadingExtractor) -> None:
        """can_handle returns True for heading tokens."""
        assert extractor.can_handle({"type": "heading"}) is True

    def test_cannot_handle_paragraph_token(self, extractor: HeadingExtractor) -> None:
        """can_handle returns False for paragraph tokens."""
        assert extractor.can_handle({"type": "paragraph"}) is False

    def test_cannot_handle_unknown_token(self, extractor: HeadingExtractor) -> None:
        """can_handle returns False for unknown token types."""
        assert extractor.can_handle({"type": "foobar"}) is False


class TestHeadingExtractorExtract:
    """Tests for HeadingExtractor.extract output and edge cases."""

    def test_returns_block_with_heading_type(self, extractor: HeadingExtractor) -> None:
        """Extract returns a Block with type='heading'."""
        result = extractor.extract(_heading_token(1, "Title"))
        assert isinstance(result, Block)
        assert result.type == "heading"

    def test_extracts_level(self, extractor: HeadingExtractor) -> None:
        """Extract preserves heading level for all valid levels 1–6."""
        for level in range(1, 7):
            result = extractor.extract(_heading_token(level, "Text"))
            assert result is not None
            assert result.attrs["level"] == level

    def test_extracts_text(self, extractor: HeadingExtractor) -> None:
        """Extract captures the heading text content."""
        result = extractor.extract(_heading_token(2, "My Heading"))
        assert result is not None
        assert result.attrs["text"] == "My Heading"

    def test_returns_none_for_empty_children(self, extractor: HeadingExtractor) -> None:
        """Extract returns None when children list is empty."""
        token = {"type": "heading", "attrs": {"level": 1}, "children": []}
        assert extractor.extract(token) is None

    def test_returns_none_for_empty_text(self, extractor: HeadingExtractor) -> None:
        """Extract returns None when the text child is an empty string."""
        token = {
            "type": "heading",
            "attrs": {"level": 1},
            "children": [{"type": "text", "raw": ""}],
        }
        assert extractor.extract(token) is None

    def test_returns_none_for_whitespace_only_text(
        self, extractor: HeadingExtractor
    ) -> None:
        """Extract returns None when the text child contains only whitespace."""
        token = {
            "type": "heading",
            "attrs": {"level": 1},
            "children": [{"type": "text", "raw": "   "}],
        }
        assert extractor.extract(token) is None

    def test_never_raises_on_malformed_token(self, extractor: HeadingExtractor) -> None:
        """Extract never raises — malformed tokens produce None."""
        assert extractor.extract({}) is None
        assert extractor.extract({"type": "heading"}) is None
        assert extractor.extract({"type": "heading", "children": [{}]}) is None
