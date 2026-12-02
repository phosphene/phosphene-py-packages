"""Tests for CoordinateExtractor and ConsumedTokenExtractor."""

from __future__ import annotations

import pytest

from phosphene.mdrag.block_rules import ConsumedTokenExtractor, CoordinateExtractor
from phosphene.mdrag.models import Block


@pytest.fixture()
def coord_extractor() -> CoordinateExtractor:
    """A fresh CoordinateExtractor for each test."""
    return CoordinateExtractor()


@pytest.fixture()
def consumed_extractor() -> ConsumedTokenExtractor:
    """A fresh ConsumedTokenExtractor for each test."""
    return ConsumedTokenExtractor()


class TestCoordinateExtractorHandles:
    """Tests for CoordinateExtractor.handles and can_handle contract."""

    def test_handles_coordinate_type(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Coordinate type is in the handled set."""
        assert "coordinate" in coord_extractor.handles

    def test_can_handle_coordinate_token(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """can_handle returns True for coordinate tokens."""
        assert coord_extractor.can_handle({"type": "coordinate"}) is True

    def test_cannot_handle_paragraph(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """can_handle returns False for paragraph tokens."""
        assert coord_extractor.can_handle({"type": "paragraph"}) is False


class TestCoordinateExtractorExtract:
    """Tests for CoordinateExtractor.extract output and edge cases."""

    def test_returns_block_with_coordinate_type(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract returns a Block with type='coordinate'."""
        result = coord_extractor.extract(
            {"type": "coordinate", "raw": "sci.bio/levin-v1"}
        )
        assert isinstance(result, Block)
        assert result.type == "coordinate"

    def test_extracts_value_from_raw(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract reads the coordinate value from attrs['value'] via raw field."""
        result = coord_extractor.extract(
            {"type": "coordinate", "raw": "sci.origins/cave-art-v1"}
        )
        assert result is not None
        assert result.attrs["value"] == "sci.origins/cave-art-v1"

    def test_extracts_value_from_text(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract falls back to the text field when raw is absent."""
        result = coord_extractor.extract(
            {"type": "coordinate", "text": "sci.bio/sapolsky-v1"}
        )
        assert result is not None
        assert result.attrs["value"] == "sci.bio/sapolsky-v1"

    def test_strips_whitespace_from_value(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract strips surrounding whitespace from the coordinate value."""
        result = coord_extractor.extract(
            {"type": "coordinate", "raw": "  sci.bio/levin-v1  "}
        )
        assert result is not None
        assert result.attrs["value"] == "sci.bio/levin-v1"

    def test_returns_none_for_empty_value(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract returns None when the coordinate value is an empty string."""
        assert coord_extractor.extract({"type": "coordinate", "raw": ""}) is None

    def test_returns_none_for_whitespace_only(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract returns None when the value is whitespace only."""
        assert coord_extractor.extract({"type": "coordinate", "raw": "   "}) is None

    def test_never_raises_on_malformed_token(
        self, coord_extractor: CoordinateExtractor
    ) -> None:
        """Extract never raises — malformed tokens produce None."""
        assert coord_extractor.extract({}) is None
        assert coord_extractor.extract({"type": "coordinate"}) is None


class TestConsumedTokenExtractor:
    """Tests for ConsumedTokenExtractor — tokens consumed at earlier pipeline stages."""

    def test_handles_uri_header(
        self, consumed_extractor: ConsumedTokenExtractor
    ) -> None:
        """uri_header is in the handled set."""
        assert "uri_header" in consumed_extractor.handles

    def test_handles_blank_line(
        self, consumed_extractor: ConsumedTokenExtractor
    ) -> None:
        """blank_line is in the handled set."""
        assert "blank_line" in consumed_extractor.handles

    def test_extract_uri_header_returns_none(
        self, consumed_extractor: ConsumedTokenExtractor
    ) -> None:
        """Extract always returns None for uri_header tokens."""
        assert (
            consumed_extractor.extract({"type": "uri_header", "raw": "sci.bio/doc"})
            is None
        )

    def test_extract_blank_line_returns_none(
        self, consumed_extractor: ConsumedTokenExtractor
    ) -> None:
        """Extract always returns None for blank_line tokens."""
        assert consumed_extractor.extract({"type": "blank_line"}) is None
