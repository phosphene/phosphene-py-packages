"""Tests for Close-Read Models and Hot CoordinateIndex Seeking."""

from __future__ import annotations

import io

import pytest

from phosphene.mdrag.close_read import (
    CloseReadGlossPayload,
    CloseReadVerbatimPayload,
    CoordinateIndex,
)
from phosphene.mdrag.engine import MarkdownEngine


def test_close_read_verbatim_zero_ellipsis_invariant() -> None:
    """Verifies that CloseReadVerbatimPayload rejects text containing ellipses."""
    valid_text = "If we consider life in terms of information alone, my contention was that we could predict none of this history."
    payload = CloseReadVerbatimPayload(
        id=":cr.lane/info-vs-energy",
        author="Nick Lane",
        work="The Vital Question",
        year=2015,
        page_coordinates="Chapter 1, p. 50",
        verbatim_text=valid_text,
    )
    assert payload.id == ":cr.lane/info-vs-energy"
    assert payload.verbatim_text == valid_text

    # Three dots ellipsis
    with pytest.raises(ValueError, match="Zero-ellipsis invariant violated"):
        CloseReadVerbatimPayload(
            id=":cr.lane/bad-ellipsis",
            author="Nick Lane",
            work="The Vital Question",
            year=2015,
            page_coordinates="p. 50",
            verbatim_text="If we consider life... we could predict none of this.",
        )

    # Unicode ellipsis
    with pytest.raises(ValueError, match="Zero-ellipsis invariant violated"):
        CloseReadVerbatimPayload(
            id=":cr.lane/bad-unicode-ellipsis",
            author="Nick Lane",
            work="The Vital Question",
            year=2015,
            page_coordinates="p. 50",
            verbatim_text="If we consider life… we could predict none of this.",
        )


def test_close_read_gloss_payload() -> None:
    """Verifies CloseReadGlossPayload validation."""
    gloss = CloseReadGlossPayload(
        id=":cr.lane/info-vs-energy-gloss",
        verbatim_ref=":cr.lane/info-vs-energy",
        gloss_text="Lane points out that genetic information alone fails to explain prokaryotic morphological stasis.",
    )
    assert gloss.verbatim_ref == ":cr.lane/info-vs-energy"


def test_coordinate_index_and_byte_seeking() -> None:
    """Verifies CoordinateIndex builds hot lookup entries and enables direct byte seeking."""
    doc_text = (
        "---\n"
        "uri: bio/lane-close-read\n"
        "title: Close Read on Lane 2015\n"
        "owner: edphos\n"
        "---\n\n"
        "# Lane Close Read\n\n"
        "### Verbatim Block\n"
        '> "If we consider life in terms of information alone, we predict none of this."\n'
        "<!-- id: :cr.lane/info-vs-energy -->\n\n"
        "```clojure:logic/statement\n"
        "{:statement/id :stmt.lane/info-vs-energy\n"
        " :statement/kind :epistemic/generalization\n"
        ' :statement/prose "Information alone fails to predict morphological stasis."}\n'
        "```\n\n"
        "```clojure:logic/sexp ; id: :sexp.lane/info-critique\n"
        "(deftheorem info-limitation [:given :cr.lane/info-vs-energy])\n"
        "```\n"
    )

    engine = MarkdownEngine()
    ast = engine.read(doc_text)

    index = CoordinateIndex.build(doc_text, ast)

    # 1. Hot lookup of coordinates
    entry_cr = index.lookup(":cr.lane/info-vs-energy")
    assert entry_cr is not None
    assert entry_cr.coordinate == ":cr.lane/info-vs-energy"

    entry_stmt = index.lookup(":stmt.lane/info-vs-energy")
    assert entry_stmt is not None
    assert entry_stmt.coordinate == ":stmt.lane/info-vs-energy"

    entry_sexp = index.lookup(":sexp.lane/info-critique")
    assert entry_sexp is not None

    # 2. Key-set filtering by prefix
    lane_keys = index.filter_keyset(":cr.lane/")
    assert len(lane_keys) == 1
    assert lane_keys[0].coordinate == ":cr.lane/info-vs-energy"

    stmt_keys = index.filter_keyset(":stmt.")
    assert len(stmt_keys) == 1
    assert stmt_keys[0].coordinate == ":stmt.lane/info-vs-energy"

    # 3. Direct byte seeking via POSIX seek
    doc_bytes = doc_text.encode("utf-8")
    sought_bytes = index.seek_content(doc_bytes, ":cr.lane/info-vs-energy")
    assert sought_bytes == b":cr.lane/info-vs-energy"

    # Verify seeking using a real stream / byte offset
    stream = io.BytesIO(doc_bytes)
    stream.seek(entry_stmt.byte_offset_start)
    read_chunk = stream.read(entry_stmt.byte_offset_end - entry_stmt.byte_offset_start)
    assert read_chunk == b":stmt.lane/info-vs-energy"
