"""Statement & Reasoning Block Data Models for mdrag.

Adheres strictly to Phosphene InvariantStatic conventions, Hickey-style
namespaced coordinates, and pure functional data modeling.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, StringConstraints

from phosphene.mdrag.core import InvariantStatic

HickeyCoordinate = Annotated[
    str,
    StringConstraints(pattern=r"^:[a-z0-9_.-]+(/[a-z0-9_.-]+)?$"),
    Field(
        description=(
            "Hickey namespaced coordinate keyword "
            "(e.g. :domain/microbiology, :stmt.bio/atp-ceiling)"
        )
    ),
]

StatementKind = Annotated[
    str,
    StringConstraints(
        pattern=r"^:epistemic/(observation|generalization|deductive-apparatus)$"
    ),
    Field(description="Sovereign statement kind (replaces Type 1/2/3)"),
]


class RefinementRecord(InvariantStatic):
    """An immutable audit / hardening refinement pass on a statement."""

    pass_number: int = Field(..., ge=1, description="Sequential refinement pass number")
    criticism: str = Field(
        ..., description="Epistemic or logical critique identified during audit"
    )
    patch: list[str] = Field(
        default_factory=list,
        description="Actions or constraints applied to patch the statement",
    )
    status: str = Field(
        default="provisional",
        description="Status of the refinement (:provisional, :hardened)",
    )


class StatementPayload(InvariantStatic):
    """Payload schema for :logic/statement blocks.

    Represents the atomic reasoned unit, pairing a canonical natural language
    formulation with structured logical annotations, boundary conditions,
    antecedent/consequent links, and layered refinement histories.
    """

    id: HickeyCoordinate
    kind: StatementKind
    prose: str = Field(
        ...,
        description="Canonical natural language formulation of the statement",
    )
    antecedents: list[HickeyCoordinate] = Field(
        default_factory=list,
        description="Antecedent statement coordinates required by this statement",
    )
    consequent: HickeyCoordinate | None = Field(
        default=None,
        description="Consequent coordinate or claim entailed by this statement",
    )
    boundary_conditions: dict[str, Any] = Field(
        default_factory=dict,
        description="Explicit physical or mathematical domain boundaries",
    )
    grounding_citations: list[str] = Field(
        default_factory=list,
        description="Supporting empirical observations or citations",
    )
    refinements: list[RefinementRecord] = Field(
        default_factory=list,
        description="Ordered history of audit and hardening refinement passes",
    )


class SexpPayload(InvariantStatic):
    """Payload schema for :logic/sexp blocks.

    Represents homoiconic Clojure code, theorem specifications, or relational
    assertions embedded within standard fenced code blocks.
    """

    id: HickeyCoordinate
    expression: str = Field(..., description="Raw Clojure S-expression string")
    eval_target: str = Field(
        default="clojure.core",
        description="Target evaluation or spec namespace",
    )


class ChiasmPayload(InvariantStatic):
    """Payload schema for :public-science/chiasm blocks.

    Captures bilateral balance coupling a slow-mode invariant against a
    fast-mode explorer across a defined physical/biological scale.
    """

    id: HickeyCoordinate
    slow_mode_invariant: str = Field(
        ..., description="Slow-mode constraint or thermodynamic dissipation"
    )
    fast_mode_explorer: str = Field(
        ..., description="Fast-mode exploratory degree of freedom"
    )
    coupling_scale: str = Field(
        ..., description="Scale or bridge across which coupling occurs"
    )
    synthesis_prose: str = Field(
        ..., description="Natural language synthesis of bilateral balance"
    )


class ModelStandupPayload(InvariantStatic):
    """Payload schema for :public-science/model-standup blocks.

    Enforces definitory stand-up first: declares state space coordinates,
    governing equations/operators, and boundary conditions directly.
    """

    id: HickeyCoordinate
    domain: HickeyCoordinate
    state_space: str = Field(
        ..., description="State space coordinates / vector definition"
    )
    governing_equation: str = Field(
        ..., description="Governing differential/difference equation"
    )
    boundary_conditions: str = Field(
        ..., description="Explicit physical boundary limits and assumptions"
    )
    precursors: list[str] = Field(
        default_factory=list,
        description="Historical precursors respected in native terms",
    )
