"""Tests for AxiomExtractor."""

from __future__ import annotations

import pytest

from phosphene.mdrag.block_rules import AxiomExtractor


@pytest.fixture()
def axiom_extractor() -> AxiomExtractor:
    """A fresh AxiomExtractor for each test."""
    return AxiomExtractor()


class TestAxiomExtractor:
    """Tests for AxiomExtractor.extract output and edge cases."""

    def test_handles_coordinate_type(self, axiom_extractor: AxiomExtractor) -> None:
        """AxiomExtractor handles coordinate tokens."""
        assert "coordinate" in axiom_extractor.handles

    def test_extracts_okr_mapping_block(self, axiom_extractor: AxiomExtractor) -> None:
        """Extract returns a Block with type='okr/mapping' when prefix matches."""
        raw = "okr/mapping: id=O1, patterns=['monster', 'woodchipper']"
        result = axiom_extractor.extract({"type": "coordinate", "raw": raw})

        assert result is not None
        assert result.type == "okr/mapping"
        assert result.attrs["id"] == "O1"
        assert result.attrs["patterns"] == ["monster", "woodchipper"]

    def test_returns_none_for_plain_coordinate(
        self, axiom_extractor: AxiomExtractor
    ) -> None:
        """Extract returns None for coordinates that are not axioms/mappings."""
        result = axiom_extractor.extract(
            {"type": "coordinate", "raw": "sci.bio/levin-v1"}
        )
        assert result is None

    def test_handles_different_quoting(self, axiom_extractor: AxiomExtractor) -> None:
        """Extract handles double and single quotes for patterns."""
        raw = 'okr/mapping: id=O2, patterns=["beads", "dolt"]'
        result = axiom_extractor.extract({"type": "coordinate", "raw": raw})

        assert result is not None
        assert result.attrs["id"] == "O2"
        assert result.attrs["patterns"] == ["beads", "dolt"]

    def test_handles_optional_spaces(self, axiom_extractor: AxiomExtractor) -> None:
        """Extract is resilient to spacing variability."""
        raw = 'okr/mapping:id=O3,patterns=["x"]'
        result = axiom_extractor.extract({"type": "coordinate", "raw": raw})
        assert result is not None
        assert result.attrs["id"] == "O3"
