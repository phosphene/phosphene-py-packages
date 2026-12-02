"""Unit and property tests for mdrag statement schemas and PublicScienceMarkdownFormatter."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from phosphene.mdrag.engine import MarkdownEngine
from phosphene.mdrag.formatters.public_science import (
    InstructionFormatter,
    PublicScienceMarkdownFormatter,
)
from phosphene.mdrag.schema import core_registry
from phosphene.mdrag.statements import (
    ChiasmPayload,
    ModelStandupPayload,
    RefinementRecord,
    SexpPayload,
    StatementPayload,
)


def test_statement_schema_validation() -> None:
    """Verifies that StatementPayload validates valid inputs and rejects invalid keys/types."""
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

    # InvariantStatic forbids extra fields
    with pytest.raises(ValidationError):
        StatementPayload(
            id=":stmt.bio/bad",
            kind=":epistemic/generalization",
            prose="Bad",
            extra_field="illegal",  # type: ignore[call-arg]
        )


def test_core_registry_schemas_valid() -> None:
    """Verifies that logic and public-science schemas in core_registry generate valid examples."""
    reg = core_registry()
    types_to_verify = [
        "logic/statement",
        "logic/sexp",
        "public-science/chiasm",
        "public-science/model-standup",
    ]
    for type_str in types_to_verify:
        schema = reg.get(type_str)
        assert schema is not None, f"Schema {type_str} should be registered"
        ex_block = schema.generate_example()
        errors = schema.validate_block(ex_block)
        assert not errors, f"Example for {type_str} failed validation: {errors}"


def test_public_science_formatter_protocol() -> None:
    """Verifies that PublicScienceMarkdownFormatter satisfies the InstructionFormatter protocol."""
    formatter = PublicScienceMarkdownFormatter()
    assert isinstance(formatter, InstructionFormatter)

    stmt = StatementPayload(
        id=":stmt.bio/atp-ceiling",
        kind=":epistemic/generalization",
        prose="Outer-membrane electron transport restricts respiratory area.",
        antecedents=[":obs.bio/respiratory-area"],
        consequent=":barrier/complex-morphology",
        boundary_conditions={"atp-min": "1.2e-14"},
        grounding_citations=["Lane (2015)"],
    )
    formatted_stmt = formatter.format(stmt)
    assert (
        "> **Statement (:stmt.bio/atp-ceiling)** [:epistemic/generalization]:"
        in formatted_stmt
    )
    assert "```clojure:logic/statement" in formatted_stmt
    assert ":statement/id :stmt.bio/atp-ceiling" in formatted_stmt

    sexp = SexpPayload(
        id=":sexp.bio/manifold-reduction",
        expression="(deftheorem singular-perturbation [:given obs] [:derives gen])",
        eval_target="phosphene.seme.statement",
    )
    formatted_sexp = formatter.format(sexp)
    assert "```clojure:logic/sexp ; id: :sexp.bio/manifold-reduction" in formatted_sexp
    assert "(deftheorem singular-perturbation" in formatted_sexp

    chiasm = ChiasmPayload(
        id=":chiasm.kaneko/noise-evolvability",
        slow_mode_invariant="Transverse Jacobian contraction buffers biochemical noise.",
        fast_mode_explorer="Dominant slow mode preserves mutational variance.",
        coupling_scale="Intracellular kinetics to macroscopic phenotype",
        synthesis_prose="Transverse buffering enables directed evolvability.",
    )
    formatted_chiasm = formatter.format(chiasm)
    assert (
        "#### Bilateral Balance (:chiasm.kaneko/noise-evolvability)" in formatted_chiasm
    )
    assert "```clojure:logic/chiasm" in formatted_chiasm

    standup = ModelStandupPayload(
        id=":model.kaneko/catalytic-reduction",
        domain=":domain/catalytic-networks",
        state_space="Continuous chemical concentrations x_i in R^D",
        governing_equation="dx_i/dt = sum v_ijk x_j x_k - mu * x_i",
        boundary_conditions="Well-mixed reaction chamber with constant external resource flux",
        precursors=["Kunihiko Kaneko (2024)"],
    )
    formatted_standup = formatter.format(standup)
    assert (
        "### Model Stand-Up: `:model.kaneko/catalytic-reduction`" in formatted_standup
    )
    assert "```clojure:logic/model-standup" in formatted_standup


def test_markdown_engine_ast_lossless_roundtrip(
    tmp_path: pytest.TempPathFactory,
) -> None:
    """Verifies that documents with formatted statements preserve their structural content."""
    formatter = PublicScienceMarkdownFormatter()
    stmt = StatementPayload(
        id=":stmt.bio/atp-ceiling",
        kind=":epistemic/generalization",
        prose="Outer-membrane electron transport restricts respiratory area.",
        antecedents=[":obs.bio/respiratory-area"],
        consequent=":barrier/complex-morphology",
    )
    sexp = SexpPayload(
        id=":sexp.bio/manifold-reduction",
        expression="(deftheorem reduction [:given :obs] [:derives :gen])",
    )

    stmt_text = formatter.format_statement(stmt)
    sexp_text = formatter.format_sexp(sexp)

    doc_text = (
        "---\n"
        "uri: bio/metabolic-scaling\n"
        "title: Metabolic Scaling Invariant\n"
        "status: active\n"
        "owner: edphos\n"
        "---\n\n"
        "# Metabolic Scaling\n\n"
        f"{stmt_text}\n\n"
        f"{sexp_text}\n"
    )

    engine = MarkdownEngine()
    ast = engine.read(doc_text)

    # Verification: AST correctly extracts frontmatter metadata and preserves document body
    assert ast.uri == "bio/metabolic-scaling"
    assert ast.metadata is not None
    assert ast.metadata.title == "Metabolic Scaling Invariant"
    assert ":stmt.bio/atp-ceiling" in ast.body
    assert ":statement/kind :epistemic/generalization" in ast.body
    assert "(deftheorem reduction" in ast.body
