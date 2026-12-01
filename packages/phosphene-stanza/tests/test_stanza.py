"""Tests for phosphene.stanza statements, close reads, indexer, and formatters."""

from __future__ import annotations

import io
import pytest
from pydantic import ValidationError

from phosphene.stanza.close_read import (
    CloseReadGlossPayload,
    CloseReadVerbatimPayload,
    CoordinateIndex,
)
from phosphene.stanza.formatters import (
    InstructionFormatter,
    PublicScienceMarkdownFormatter,
)
from phosphene.stanza.statements import (
    ChiasmPayload,
    ModelStandupPayload,
    RefinementRecord,
    SexpPayload,
    StatementPayload,
)


def test_statement_payload_and_invariants() -> None:
    """Verifies that StatementPayload enforces frozen state and validates fields."""
    refinement = RefinementRecord(
        pass_number=1,
        criticism="Needs boundary condition on ATP flux",
        patch=["add boundary :atp-min"],
        status="hardened",
    )
    stmt = StatementPayload(
        id=":stmt.bio/atp-ceiling",
        kind=":epistemic/generalization",
        prose="Outer-membrane electron transport restricts respiratory area relative to genome volume.",
        antecedents=[":obs.bio/respiratory-area", ":obs.bio/genome-volume"],
        consequent=":barrier/complex-morphology",
        boundary_conditions={"membrane-geometry": "spherical", "atp-flux": "1.2e-14"},
        grounding_citations=["Lane & Martin (2010)", "Nick Lane (2015)"],
        refinements=[refinement],
    )
    assert stmt.id == ":stmt.bio/atp-ceiling"
    assert stmt.kind == ":epistemic/generalization"
    assert len(stmt.refinements) == 1

    # Invariant: Invalid HickeyCoordinate fails validation
    with pytest.raises(ValidationError):
        StatementPayload(
            id="bad-unnamespaced-id",
            kind=":epistemic/generalization",
            prose="Bad",
        )

    # Invariant: Invalid epistemic kind fails validation
    with pytest.raises(ValidationError):
        StatementPayload(
            id=":stmt.bio/bad-kind",
            kind=":invalid/kind",
            prose="Bad",
        )


def test_close_read_verbatim_zero_ellipsis_invariant() -> None:
    """Verifies that CloseReadVerbatimPayload rejects text containing ellipses."""
    valid_text = "If we consider life in terms of information alone, we could predict none of this history."
    payload = CloseReadVerbatimPayload(
        id=":cr.lane/info-vs-energy",
        author="Nick Lane",
        work="The Vital Question",
        year=2015,
        page_coordinates="Chapter 1, p. 50",
        verbatim_text=valid_text,
    )
    assert payload.id == ":cr.lane/info-vs-energy"

    with pytest.raises(ValueError, match="Zero-ellipsis invariant violated"):
        CloseReadVerbatimPayload(
            id=":cr.lane/bad-ellipsis",
            author="Nick Lane",
            work="The Vital Question",
            year=2015,
            page_coordinates="p. 50",
            verbatim_text="If we consider life... we could predict none of this.",
        )


def test_public_science_formatter_protocol() -> None:
    """Verifies that PublicScienceMarkdownFormatter satisfies InstructionFormatter."""
    formatter = PublicScienceMarkdownFormatter()
    assert isinstance(formatter, InstructionFormatter)

    stmt = StatementPayload(
        id=":stmt.bio/atp-ceiling",
        kind=":epistemic/generalization",
        prose="Outer-membrane electron transport restricts respiratory area.",
        antecedents=[":obs.bio/respiratory-area"],
        consequent=":barrier/complex-morphology",
    )
    formatted_stmt = formatter.format(stmt)
    assert "> **Statement (:stmt.bio/atp-ceiling)** [:epistemic/generalization]:" in formatted_stmt
    assert "```clojure:logic/statement" in formatted_stmt

    sexp = SexpPayload(
        id=":sexp.bio/manifold-reduction",
        expression="(deftheorem singular-perturbation [:given obs] [:derives gen])",
    )
    formatted_sexp = formatter.format(sexp)
    assert "(deftheorem singular-perturbation" in formatted_sexp


def test_coordinate_index_seeking() -> None:
    """Verifies CoordinateIndex hot lookups, key-set filtering, and POSIX byte seeking."""
    doc_text = (
        "# Lane Close Read\n\n"
        '<a id="cr-lane-001"></a>\n'
        "### Verbatim Block\n"
        '> "If we consider life in terms of information alone, we predict none of this."\n'
        "<!-- id: :cr.lane/info-vs-energy -->\n\n"
        "```clojure:logic/statement\n"
        "{:statement/id :stmt.lane/info-vs-energy\n"
        " :statement/kind :epistemic/generalization\n"
        ' :statement/prose "Information alone fails to predict morphological stasis."}\n'
        "```\n"
    )

    index = CoordinateIndex.build(doc_text, uri="bio/lane-close-read")

    # Hot lookup
    entry = index.lookup(":cr.lane/info-vs-energy")
    assert entry is not None
    assert entry.coordinate == ":cr.lane/info-vs-energy"

    # HTML anchor lookup
    entry_anchor = index.lookup("cr-lane-001")
    assert entry_anchor is not None

    # Keyset prefix filtering
    lane_keys = index.filter_keyset(":cr.lane/")
    assert len(lane_keys) == 1

    # POSIX byte seeking
    doc_bytes = doc_text.encode("utf-8")
    sought = index.seek_content(doc_bytes, ":cr.lane/info-vs-energy")
    assert sought == b":cr.lane/info-vs-energy"

    stream = io.BytesIO(doc_bytes)
    stream.seek(entry.byte_offset_start)
    assert stream.read(len(b":cr.lane/info-vs-energy")) == b":cr.lane/info-vs-energy"

def test_open_world_attribute_accretion():
    """Verify that InvariantStatic models allow open-world attribute accretion without rejection."""
    payload = StatementPayload(
        id=":stmt.bio/open-world-test",
        kind=":epistemic/observation",
        prose="Empirical trace under OWA.",
        custom_unmodeled_attr="preserved",
        provenance={"annotator": "edphos", "cycle": 2},
    )
    assert payload.id == ":stmt.bio/open-world-test"
    assert getattr(payload, "custom_unmodeled_attr") == "preserved"
    assert getattr(payload, "provenance") == {"annotator": "edphos", "cycle": 2}
