"""Tests for section-level URI addressability — T-044.

Covers:
- slugify() helper
- MarkdownAST.addresses() — canonical fragment enumeration
- MarkdownAST.resolve_fragment() — slug, type+index, and seq-index resolution
- MarkdownEngine.resolve() — full address parsing and dispatch
"""

from __future__ import annotations

from pathlib import Path

import pytest

from phosphene.mdrag.engine import MarkdownEngine
from phosphene.mdrag.logic import slugify
from phosphene.mdrag.models import MarkdownAST

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_DOC = """\
---
uri: sci.bio/test-subject
id: sci.bio/test-subject
title: Test Subject
---

# Test Subject

A short paragraph about the subject.

## Stress and Dominance

Research on stress hormones and social hierarchy.

## Behavioral Inhibition

Downstream effects of glucocorticoid exposure.
"""


@pytest.fixture()
def engine() -> MarkdownEngine:
    """A default MarkdownEngine instance."""
    return MarkdownEngine()


@pytest.fixture()
def ast(engine: MarkdownEngine) -> MarkdownAST:
    """A parsed MarkdownAST from SAMPLE_DOC."""
    return engine.read(SAMPLE_DOC)


# ---------------------------------------------------------------------------
# slugify
# ---------------------------------------------------------------------------


class TestSlugify:
    """Unit tests for the slugify() helper."""

    def test_simple_lowercase(self) -> None:
        """Lowercase words are passed through unchanged."""
        assert slugify("hello world") == "hello-world"

    def test_mixed_case(self) -> None:
        """Mixed case is lowercased."""
        assert slugify("Stress and Dominance") == "stress-and-dominance"

    def test_punctuation_stripped(self) -> None:
        """Punctuation is replaced with hyphens and collapsed."""
        assert slugify("Block 1: Origins") == "block-1-origins"

    def test_leading_trailing_hyphens_removed(self) -> None:
        """Leading and trailing hyphens are stripped."""
        assert slugify("--hello--") == "hello"

    def test_numbers_preserved(self) -> None:
        """Numeric characters are preserved."""
        assert slugify("Section 42") == "section-42"


# ---------------------------------------------------------------------------
# MarkdownAST.addresses()
# ---------------------------------------------------------------------------


class TestAddresses:
    """Tests for MarkdownAST.addresses()."""

    def test_returns_list_of_triples(self, ast: MarkdownAST) -> None:
        """Each entry is a (fragment, seq_index, block) triple."""
        addrs = ast.addresses()
        assert all(len(a) == 3 for a in addrs)

    def test_seq_index_fragments_present(self, ast: MarkdownAST) -> None:
        """Every block has at least a numeric sequence fragment."""
        addrs = ast.addresses()
        seq_frags = {frag for frag, _, _ in addrs if frag.isdigit()}
        assert len(seq_frags) == len(ast.blocks)

    def test_heading_slugs_present(self, ast: MarkdownAST) -> None:
        """Heading blocks contribute slug fragments."""
        addrs = ast.addresses()
        slugs = {frag for frag, _, block in addrs if block.type == "heading"}
        assert "stress-and-dominance" in slugs
        assert "behavioral-inhibition" in slugs

    def test_type_index_fragments_present(self, ast: MarkdownAST) -> None:
        """Type+index fragments are generated for every block."""
        addrs = ast.addresses()
        type_frags = {
            frag for frag, _, _ in addrs if "." in frag and not frag[0].isdigit()
        }
        assert "heading.1" in type_frags
        assert "heading.2" in type_frags
        assert "paragraph.1" in type_frags


# ---------------------------------------------------------------------------
# MarkdownAST.resolve_fragment()
# ---------------------------------------------------------------------------


class TestResolveFragment:
    """Tests for MarkdownAST.resolve_fragment()."""

    def test_resolve_by_heading_slug(self, ast: MarkdownAST) -> None:
        """Slug resolution returns the correct heading block."""
        block = ast.resolve_fragment("stress-and-dominance")
        assert block is not None
        assert block.type == "heading"
        assert block.attrs["text"] == "Stress and Dominance"

    def test_resolve_second_heading_slug(self, ast: MarkdownAST) -> None:
        """Second heading slug resolves correctly."""
        block = ast.resolve_fragment("behavioral-inhibition")
        assert block is not None
        assert block.attrs["text"] == "Behavioral Inhibition"

    def test_resolve_by_type_index(self, ast: MarkdownAST) -> None:
        """Type+index resolution returns the Nth block of that type."""
        block = ast.resolve_fragment("heading.1")
        assert block is not None
        assert block.type == "heading"
        assert block.attrs["text"] == "Test Subject"

    def test_resolve_second_heading_by_type_index(self, ast: MarkdownAST) -> None:
        """heading.2 returns the second heading."""
        block = ast.resolve_fragment("heading.2")
        assert block is not None
        assert block.attrs["text"] == "Stress and Dominance"

    def test_resolve_by_seq_index(self, ast: MarkdownAST) -> None:
        """Raw sequence index resolves to the block at that position."""
        block = ast.resolve_fragment("0")
        assert block is not None
        assert block == ast.blocks[0]

    def test_resolve_unknown_slug_returns_none(self, ast: MarkdownAST) -> None:
        """Unknown slug returns None."""
        assert ast.resolve_fragment("nonexistent-section") is None

    def test_resolve_out_of_range_seq_returns_none(self, ast: MarkdownAST) -> None:
        """Out-of-range sequence index returns None."""
        assert ast.resolve_fragment("9999") is None

    def test_resolve_out_of_range_type_index_returns_none(
        self, ast: MarkdownAST
    ) -> None:
        """Type+index beyond available blocks returns None."""
        assert ast.resolve_fragment("heading.99") is None


# ---------------------------------------------------------------------------
# MarkdownEngine.resolve() — fragment-only (no disk I/O)
# ---------------------------------------------------------------------------


class TestEngineResolveNoAddress:
    """Tests for MarkdownEngine.resolve() edge cases that don't need disk."""

    def test_resolve_without_hash_returns_none(self, engine: MarkdownEngine) -> None:
        """Address without # fragment separator returns None immediately."""
        result = engine.resolve("sci.bio/sapolsky-robert")
        assert result is None

    def test_resolve_missing_file_returns_none(
        self, engine: MarkdownEngine, tmp_path
    ) -> None:
        """Non-existent document path returns None."""
        result = engine.resolve(
            "sci.bio/no-such-doc#heading.1", wiki_root=str(tmp_path)
        )
        assert result is None


class TestEngineResolveWithResolver:
    """Tests for MarkdownEngine.resolve() using a PathResolver lambda."""

    def test_resolve_full_address_with_lambda(self, tmp_path) -> None:
        """Full address resolves via a custom resolver lambda."""
        # Setup file
        doc_dir = tmp_path / "sci.bio"
        doc_dir.mkdir(parents=True)
        doc_file = doc_dir / "test-subject.md"
        doc_file.write_text(SAMPLE_DOC)

        # Injected resolver
        def mock_resolver(uri: str) -> Path | None:
            if uri == "sci.bio/test-subject":
                return doc_file
            return None

        engine = MarkdownEngine(resolver=mock_resolver)
        block = engine.resolve("sci.bio/test-subject#stress-and-dominance")

        assert block is not None
        assert block.type == "heading"
        assert block.attrs["text"] == "Stress and Dominance"

    def test_resolve_legacy_fallback(self, engine: MarkdownEngine, tmp_path) -> None:
        """Legacy wiki_root argument still works for backwards compatibility."""
        doc_dir = tmp_path / "sci.bio"
        doc_dir.mkdir(parents=True)
        (doc_dir / "test-subject.md").write_text(SAMPLE_DOC)

        # No resolver, use legacy wiki_root
        block = engine.resolve("sci.bio/test-subject#0", wiki_root=str(tmp_path))
        assert block is not None
        assert block.type == "heading"
        assert block.attrs["text"] == "Test Subject"

    def test_resolver_missing_uri_returns_none(self, tmp_path) -> None:
        """If resolver returns None, resolve() returns None."""
        engine = MarkdownEngine(resolver=lambda _: None)
        result = engine.resolve("any/uri#heading.1")
        assert result is None
