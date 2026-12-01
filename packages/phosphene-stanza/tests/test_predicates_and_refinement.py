"""Unit tests for phosphene.stanza query lenses and zero-gating architecture."""

from __future__ import annotations

import pytest

from phosphene.stanza.close_read import CoordinateIndex
from phosphene.stanza.predicates import (
    DocumentAuditReport,
    Observation,
    audit_document,
    lens_close_reading_ellipses,
    lens_statement_grounding,
)
from phosphene.stanza.refinement import (
    apply_block_patch,
    generate_modification_queries,
)


def test_lens_close_reading_ellipses_observational() -> None:
    """Verifies that lens_close_reading_ellipses observes without gating or raising errors."""
    clean_doc = (
        "### Verbatim Block (:cr.lane/info-clean)\n"
        "> If we consider life in terms of information alone, we predict none of this history.\n"
    )
    obs = lens_close_reading_ellipses(clean_doc, CoordinateIndex.build(clean_doc))
    assert len(obs) == 0

    doc_with_ellipsis = (
        "### Verbatim Block (:cr.lane/info-elided)\n"
        "> If we consider life... we predict none of this history.\n"
    )
    obs = lens_close_reading_ellipses(
        doc_with_ellipsis, CoordinateIndex.build(doc_with_ellipsis)
    )
    assert len(obs) == 1
    assert obs[0].lens_id == ":lens/verbatim-contains-ellipsis"
    assert obs[0].coordinate == ":cr.lane/info-elided"


def test_audit_document_zero_gating() -> None:
    """Verifies that audit_document is pure observational analysis with zero gating."""
    doc = (
        "# Model Notes\n\n"
        "### Verbatim Block (:cr.lane/quote)\n"
        "> Here is a quote... with an ellipsis.\n\n"
        "```clojure:logic/statement\n"
        "{:statement/id :stmt.bio/atp\n"
        " :statement/kind :epistemic/generalization\n"
        ' :statement/prose "Metabolic rate scales sublinearly."\n'
        " :statement/antecedents [:obs.bio/surface-area]}\n"
        "```\n\n"
        "```clojure:logic/chiasm\n"
        "{:chiasm/id :chiasm.generic/example\n"
        ' :custom/open-world-key "preserved without gating"}\n'
        "```\n"
    )
    report = audit_document(doc)
    assert isinstance(report, DocumentAuditReport)
    # Output is completely valid; lenses simply record observations
    lens_ids = {o.lens_id for o in report.observations}
    assert ":lens/verbatim-contains-ellipsis" in lens_ids
    assert ":lens/statement-grounding-profile" in lens_ids
    assert ":lens/chiasm-structure" in lens_ids


def test_asynchronous_counterexample_refinement_queries() -> None:
    """Verifies generating targeted modification queries from post-hoc recipe observations."""
    doc = (
        "# Close Read\n\n"
        "### Verbatim Block (:cr.lane/sample)\n"
        "> Elided passage... requiring unabridged expansion.\n\n"
        "```clojure:logic/statement\n"
        "{:statement/id :stmt.bio/ungrounded\n"
        " :statement/antecedents [:obs.bio/mitochondrial-density]}\n"
        "```\n"
    )
    report = audit_document(doc)
    queries = generate_modification_queries(report)
    assert len(queries) == 2

    # Query 1: Close reading unabridged quote modification query
    q1 = next(q for q in queries if q.target_coordinate == ":cr.lane/sample")
    assert "Provide the complete, unabridged source excerpt" in q1.directive
    assert "Elided passage..." in (q1.observed_snippet or "")
    assert "### Asynchronous Counterexample Refinement Directive" in q1.rendered_prompt

    # Query 2: Statement grounding modification query
    q2 = next(q for q in queries if q.target_coordinate == ":stmt.bio/ungrounded")
    assert "Supply supporting citation anchors" in q2.directive


def test_apply_block_patch_surgical_replacement() -> None:
    """Verifies targeted coordinate replacement for multi-turn editing without gating."""
    doc = (
        "# Main Heading\n\n"
        "Important context.\n\n"
        "```clojure:logic/statement\n"
        "{:statement/id :stmt.bio/atp\n"
        ' :statement/prose "Old formulation"}\n'
        "```\n\n"
        "Preserved tail.\n"
    )
    res = apply_block_patch(
        doc,
        ":stmt.bio/atp",
        ':statement/id :stmt.bio/atp\n :statement/prose "Enriched formulation"',
    )
    assert res.success is True
    assert "Important context." in res.patched_doc
    assert "Preserved tail." in res.patched_doc
    assert ' :statement/prose "Enriched formulation"' in res.patched_doc
