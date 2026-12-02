"""Tests for phosphene.mdrag.genealogy — morphism extraction.

Covers:
- MorphismTarget.from_text(): corpus URI extraction, external classification
- GenealogyExtractor.extract(): section detection, typed section parsing,
  downstream separation, absent section handling, incomplete items
- GenealogyResult.has_content() and to_dict()
- Integration: extraction against synthetic ASTs matching the five-block format
"""

from __future__ import annotations

from phosphene.mdrag.genealogy import (
    GenealogyExtractor,
    GenealogyResult,
    MorphismTarget,
)
from phosphene.mdrag.models import Block, MarkdownAST

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_ast(uri: str, blocks: list[Block]) -> MarkdownAST:
    """Build a minimal synthetic MarkdownAST.

    Args:
        uri: Document URI.
        blocks: Block sequence.

    Returns:
        MarkdownAST ready for extraction.
    """
    return MarkdownAST(uri=uri, blocks=blocks)


def _genealogy_ast(
    builds_on: list[str] | None = None,
    converges_with: list[str] | None = None,
    departs_from: list[str] | None = None,
    responds_to: list[str] | None = None,
    downstream: list[str] | None = None,
    uri: str = "biol/test-doc",
) -> MarkdownAST:
    """Build a synthetic AST with a full Genealogy section.

    Args:
        builds_on: Items for Builds on: section.
        converges_with: Items for Converges with: section.
        departs_from: Items for Departs from: section.
        responds_to: Items for Responds to: section.
        downstream: Items for Downstream: section.
        uri: Document URI.

    Returns:
        MarkdownAST with the Genealogy section populated.
    """
    blocks: list[Block] = [
        Block(type="heading", attrs={"level": 1, "text": "Doc Title"}),
        Block(type="heading", attrs={"level": 2, "text": "Genealogy"}),
    ]
    sections = [
        ("Builds on:", builds_on or []),
        ("Converges with:", converges_with or []),
        ("Departs from:", departs_from or []),
        ("Responds to:", responds_to or []),
        ("Downstream:", downstream or []),
    ]
    for label, items in sections:
        if items:
            blocks.append(Block(type="paragraph", attrs={"content": label}))
            blocks.append(Block(type="list", attrs={"ordered": False, "items": items}))
    blocks.append(Block(type="heading", attrs={"level": 2, "text": "Claims"}))
    return _make_ast(uri, blocks)


# ---------------------------------------------------------------------------
# MorphismTarget.from_text
# ---------------------------------------------------------------------------


class TestMorphismTargetFromText:
    """Tests for MorphismTarget.from_text()."""

    def test_plain_text_is_external(self) -> None:
        """Plain text target is classified as external, not resolved."""
        t = MorphismTarget.from_text("Friston — free energy principle")
        assert t.resolved is False
        assert t.uri is None
        assert t.raw_text == "Friston — free energy principle"

    def test_wiki_link_is_corpus(self) -> None:
        """[[uri]] wiki link is classified as corpus and URI is extracted."""
        t = MorphismTarget.from_text(
            "[[sci.origins/valence-ingress-framework]] — uses Levin's claim"
        )
        assert t.resolved is True
        assert t.uri == "sci.origins/valence-ingress-framework"
        assert "sci.origins/valence-ingress-framework" in t.raw_text

    def test_raw_text_always_preserved(self) -> None:
        """Raw text is preserved in full for both corpus and external targets."""
        raw = "[[biol/levin-michael]] — bioelectricity as cognition substrate"
        t = MorphismTarget.from_text(raw)
        assert t.raw_text == raw

    def test_incomplete_bracket_not_resolved(self) -> None:
        """Incomplete bracket notation is not resolved as a URI."""
        t = MorphismTarget.from_text("[")
        assert t.resolved is False
        assert t.uri is None

    def test_whitespace_stripped(self) -> None:
        """Leading/trailing whitespace is stripped from raw text."""
        t = MorphismTarget.from_text("  Turing (1952) — morphogenesis  ")
        assert t.raw_text == "Turing (1952) — morphogenesis"

    def test_wiki_link_mid_text(self) -> None:
        """Wiki link embedded mid-text is still extracted correctly."""
        t = MorphismTarget.from_text(
            "See [[concepts/emergence]] for background on self-organization"
        )
        assert t.resolved is True
        assert t.uri == "concepts/emergence"


# ---------------------------------------------------------------------------
# GenealogyExtractor.extract
# ---------------------------------------------------------------------------


class TestGenealogyExtractorNoSection:
    """Tests for documents without a Genealogy section."""

    def test_returns_none_when_no_genealogy(self) -> None:
        """Returns None when no ## Genealogy heading is present."""
        ast = _make_ast(
            "biol/no-genealogy",
            [
                Block(type="heading", attrs={"level": 1, "text": "Title"}),
                Block(type="paragraph", attrs={"content": "Just some text."}),
            ],
        )
        result = GenealogyExtractor().extract(ast)
        assert result is None

    def test_returns_none_for_empty_blocks(self) -> None:
        """Returns None when block list is empty."""
        ast = _make_ast("biol/empty", [])
        assert GenealogyExtractor().extract(ast) is None


class TestGenealogyExtractorForwardMorphisms:
    """Tests for forward morphism extraction."""

    def test_builds_on_extracted(self) -> None:
        """Items under Builds on: map to builds-on morphism type."""
        ast = _genealogy_ast(builds_on=["Turing (1952) — morphogenesis", "Waddington"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert "builds-on" in result.forward
        assert len(result.forward["builds-on"]) == 2
        assert (
            result.forward["builds-on"][0].raw_text == "Turing (1952) — morphogenesis"
        )

    def test_converges_with_extracted(self) -> None:
        """Items under Converges with: map to converges-with morphism type."""
        ast = _genealogy_ast(converges_with=["Friston — free energy principle"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert "converges-with" in result.forward
        assert (
            result.forward["converges-with"][0].raw_text
            == "Friston — free energy principle"
        )

    def test_departs_from_extracted(self) -> None:
        """Items under Departs from: map to departs-from morphism type."""
        ast = _genealogy_ast(departs_from=["Neo-Darwinian synthesis"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert "departs-from" in result.forward

    def test_responds_to_extracted(self) -> None:
        """Items under Responds to: map to responds-to morphism type."""
        ast = _genealogy_ast(responds_to=["The free will literature"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert "responds-to" in result.forward

    def test_all_four_forward_types(self) -> None:
        """All four forward section types are extracted independently."""
        ast = _genealogy_ast(
            builds_on=["A"],
            converges_with=["B"],
            departs_from=["C"],
            responds_to=["D"],
        )
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert set(result.forward.keys()) == {
            "builds-on",
            "converges-with",
            "departs-from",
            "responds-to",
        }

    def test_source_uri_is_document_uri(self) -> None:
        """GenealogyResult.source_uri matches the document URI."""
        ast = _genealogy_ast(builds_on=["X"], uri="biol/sapolsky-robert")
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert result.source_uri == "biol/sapolsky-robert"


class TestGenealogyExtractorDownstream:
    """Tests for downstream declaration separation."""

    def test_downstream_separated_from_forward(self) -> None:
        """Downstream items are in result.downstream, not result.forward."""
        ast = _genealogy_ast(
            builds_on=["Turing"],
            downstream=[
                "[[sci.origins/valence-ingress-framework]] — uses Levin's claim"
            ],
        )
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert len(result.downstream) == 1
        assert "builds-on" in result.forward
        assert "downstream" not in result.forward

    def test_downstream_corpus_uri_extracted(self) -> None:
        """Downstream wiki links are classified as corpus."""
        ast = _genealogy_ast(
            downstream=["[[sci.origins/valence-ingress-framework]] — grounding claim"]
        )
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert result.downstream[0].resolved is True
        assert result.downstream[0].uri == "sci.origins/valence-ingress-framework"

    def test_downstream_external_preserved(self) -> None:
        """Downstream external references are preserved as raw text."""
        ast = _genealogy_ast(downstream=["Observatory.wiki — contributor"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        assert result.downstream[0].resolved is False
        assert result.downstream[0].raw_text == "Observatory.wiki — contributor"


class TestGenealogyExtractorEdgeCases:
    """Tests for edge cases and robustness."""

    def test_stops_at_next_h2(self) -> None:
        """Extraction stops at the next ## heading after Genealogy."""
        ast = _genealogy_ast(builds_on=["Turing"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        # Claims section items should not appear in morphisms
        assert all(
            "Claims" not in str(t.raw_text)
            for targets in result.forward.values()
            for t in targets
        )

    def test_incomplete_responds_to_not_included(self) -> None:
        """Incomplete bracket items are excluded from to_dict output."""
        ast = _genealogy_ast(responds_to=["["])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        d = result.to_dict()
        assert "responds-to" not in d.get("forward", {})

    def test_empty_sections_not_in_result(self) -> None:
        """Forward types with no valid items are omitted from to_dict."""
        ast = _genealogy_ast(builds_on=["Turing"])
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        d = result.to_dict()
        # Only builds-on should appear — other empty sections omitted
        assert "builds-on" in d.get("forward", {})
        assert "converges-with" not in d.get("forward", {})

    def test_mixed_corpus_and_external_in_same_section(self) -> None:
        """A section can contain both corpus and external targets."""
        ast = _genealogy_ast(
            builds_on=[
                "[[biol/levin-michael]] — bioelectricity",
                "Turing (1952) — morphogenesis",
            ]
        )
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        targets = result.forward["builds-on"]
        resolved = [t for t in targets if t.resolved]
        external = [t for t in targets if not t.resolved]
        assert len(resolved) == 1
        assert len(external) == 1


# ---------------------------------------------------------------------------
# GenealogyResult.has_content and to_dict
# ---------------------------------------------------------------------------


class TestGenealogyResult:
    """Tests for GenealogyResult utility methods."""

    def test_has_content_false_when_empty(self) -> None:
        """has_content() returns False when no morphisms were extracted."""
        result = GenealogyResult(source_uri="biol/empty")
        assert result.has_content() is False

    def test_has_content_true_with_forward(self) -> None:
        """has_content() returns True when forward morphisms are present."""
        result = GenealogyResult(
            source_uri="biol/test",
            forward={"builds-on": [MorphismTarget("Turing", None, False)]},
        )
        assert result.has_content() is True

    def test_has_content_true_with_downstream(self) -> None:
        """has_content() returns True when downstream entries are present."""
        result = GenealogyResult(
            source_uri="biol/test",
            downstream=[MorphismTarget("[[sci.origins/x]]", "sci.origins/x", True)],
        )
        assert result.has_content() is True

    def test_to_dict_structure(self) -> None:
        """to_dict() produces the expected nested structure."""
        ast = _genealogy_ast(
            builds_on=["Turing (1952)"],
            downstream=["[[sci.origins/vif]] — grounding"],
            uri="biol/levin",
        )
        result = GenealogyExtractor().extract(ast)
        assert result is not None
        d = result.to_dict()
        assert d["source_uri"] == "biol/levin"
        assert d["forward"]["builds-on"][0]["raw"] == "Turing (1952)"
        assert d["forward"]["builds-on"][0]["resolved"] is False
        assert d["downstream"][0]["uri"] == "sci.origins/vif"
        assert d["downstream"][0]["resolved"] is True

    def test_to_dict_omits_empty_forward(self) -> None:
        """to_dict() omits 'forward' key when no valid forward morphisms exist."""
        result = GenealogyResult(source_uri="biol/test")
        d = result.to_dict()
        assert "forward" not in d

    def test_to_dict_omits_empty_downstream(self) -> None:
        """to_dict() omits 'downstream' key when no downstream entries exist."""
        result = GenealogyResult(source_uri="biol/test")
        d = result.to_dict()
        assert "downstream" not in d
