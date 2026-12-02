"""Tests for ParagraphExtractor — isolated token-level tests.

Covers both paragraph extraction and coordinate discrimination.
"""

from __future__ import annotations

import pytest

from phosphene.mdrag.block_rules import ParagraphExtractor
from phosphene.mdrag.models import Block


@pytest.fixture()
def extractor() -> ParagraphExtractor:
    """A fresh ParagraphExtractor for each test."""
    return ParagraphExtractor()


def _para_token(*children: dict) -> dict:
    """Constructs a minimal mistune paragraph token."""
    return {"type": "paragraph", "children": list(children)}


def _text_child(text: str) -> dict:
    """Constructs a mistune text child node."""
    return {"type": "text", "raw": text}


def _coord_child(value: str) -> dict:
    """Constructs a mistune coordinate child node."""
    return {"type": "coordinate", "raw": value}


class TestParagraphExtractorHandles:
    """Tests for ParagraphExtractor.handles and can_handle contract."""

    def test_handles_paragraph_type(self, extractor: ParagraphExtractor) -> None:
        """Paragraph type is in the handled set."""
        assert "paragraph" in extractor.handles

    def test_can_handle_paragraph_token(self, extractor: ParagraphExtractor) -> None:
        """can_handle returns True for paragraph tokens."""
        assert extractor.can_handle({"type": "paragraph"}) is True

    def test_cannot_handle_heading_token(self, extractor: ParagraphExtractor) -> None:
        """can_handle returns False for heading tokens."""
        assert extractor.can_handle({"type": "heading"}) is False


class TestParagraphExtractorBasic:
    """Tests for standard paragraph extraction behaviour."""

    def test_returns_block_with_paragraph_type(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Extract returns a Block with type='paragraph'."""
        result = extractor.extract(_para_token(_text_child("Hello world.")))
        assert isinstance(result, Block)
        assert result.type == "paragraph"

    def test_extracts_text_content(self, extractor: ParagraphExtractor) -> None:
        """Extract preserves the paragraph text in attrs['content']."""
        result = extractor.extract(_para_token(_text_child("Some content.")))
        assert result is not None
        assert result.attrs["content"] == "Some content."

    def test_concatenates_multiple_text_children(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Extract concatenates multiple inline text children into one string."""
        result = extractor.extract(
            _para_token(_text_child("Hello "), _text_child("world."))
        )
        assert result is not None
        assert result.attrs["content"] == "Hello world."

    def test_returns_none_for_empty_paragraph(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Extract returns None for a paragraph with no children."""
        assert extractor.extract(_para_token()) is None

    def test_returns_none_for_whitespace_only(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Extract returns None when content collapses to whitespace only."""
        assert extractor.extract(_para_token(_text_child("   "))) is None

    def test_never_raises_on_malformed_token(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Extract never raises — malformed tokens produce None."""
        assert extractor.extract({}) is None
        assert extractor.extract({"type": "paragraph"}) is None


class TestParagraphCoordinateDiscrimination:
    """Tests for coordinate promotion within paragraph tokens."""

    def test_single_coordinate_child_becomes_coordinate_block(
        self, extractor: ParagraphExtractor
    ) -> None:
        """A paragraph whose sole child is a coordinate text is promoted to type='coordinate'."""
        token = _para_token(_text_child("{:sci.bio/levin-v1}"))
        result = extractor.extract(token)
        assert result is not None
        assert result.type == "coordinate"

    def test_coordinate_block_carries_correct_value(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Promoted coordinate block carries the URI in attrs['value']."""
        token = _para_token(_text_child("{:sci.bio/levin-v1}"))
        result = extractor.extract(token)
        assert result is not None
        assert result.attrs["value"] == "sci.bio/levin-v1"

    def test_two_text_children_not_promoted_to_coordinate(
        self, extractor: ParagraphExtractor
    ) -> None:
        """Multi-child paragraphs are not promoted even if one child is a coordinate."""
        token = _para_token(_text_child("{:sci.bio/levin-v1}"), _text_child(" extra"))
        result = extractor.extract(token)
        assert result is not None
        assert result.type == "paragraph"

    def test_non_coordinate_single_child_stays_paragraph(
        self, extractor: ParagraphExtractor
    ) -> None:
        """A single non-coordinate text child remains type='paragraph'."""
        token = _para_token(_text_child("Just a sentence."))
        result = extractor.extract(token)
        assert result is not None
        assert result.type == "paragraph"

    def test_inline_coordinate_child_preserved_in_paragraph(
        self, extractor: ParagraphExtractor
    ) -> None:
        """An inline coordinate child node is rendered as {:value} in attrs['content']."""
        token = _para_token(_text_child("See "), _coord_child("sci.bio/levin-v1"))
        result = extractor.extract(token)
        assert result is not None
        assert result.type == "paragraph"
        assert "{:sci.bio/levin-v1}" in result.attrs["content"]
