"""Tests for BoundaryPayload and Predicate-Boundary Decomposition in Python."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from phosphene.stanza.statements import (
    BoundaryPayload,
    StatementPayload,
)


def test_valid_statement_and_boundary_dyad() -> None:
    stmt = StatementPayload(
        id=":stmt.cybernetics/ashby-homeostat",
        kind=":epistemic/generalization",
        prose="Ashby's Homeostat operates deterministically; its state space is bounded by mechanical uniselector stepping switches.",
        antecedents=[":ashby/1940", ":cannon/1932"],
    )
    assert stmt.id == ":stmt.cybernetics/ashby-homeostat"

    bnd = BoundaryPayload(
        id=":bound.cybernetics/ashby-no-neurophys",
        target=stmt.id,
        kind=":boundary/ontological-exclusion",
        negation="No structural identity with central nervous system tissue or synaptic plasticity.",
        mode=":boundary.mode/existence-proof-only",
        grounding=["Wisdom (1951), p. 9"],
    )
    assert bnd.target == ":stmt.cybernetics/ashby-homeostat"
    assert bnd.kind == ":boundary/ontological-exclusion"
    assert bnd.mode == ":boundary.mode/existence-proof-only"


def test_invalid_boundary_kind() -> None:
    with pytest.raises(ValidationError):
        BoundaryPayload(
            id=":bound.broken/bad-kind",
            target=":stmt.valid/target",
            kind=":boundary/not-a-valid-kind",  # type: ignore
            negation="Exclusion.",
        )


def test_invalid_target_coordinate() -> None:
    with pytest.raises(ValidationError):
        BoundaryPayload(
            id=":bound.broken/bad-target",
            target="unnamespaced-target",
            kind=":boundary/scale-ceiling",
            negation="Exclusion.",
        )
