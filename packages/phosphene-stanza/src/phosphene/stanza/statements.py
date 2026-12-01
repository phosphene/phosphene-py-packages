"""Statement, Boundary, and reasoning block models for phosphene.stanza.

Adheres strictly to InvariantStatic conventions, Hickey-style namespaced
coordinates, and pure functional data modeling under the Open-World Assumption (OWA).
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, StringConstraints

from phosphene.stanza.core import InvariantStatic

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

BoundaryKind = Annotated[
    str,
    StringConstraints(
        pattern=r"^:boundary/(ontological-exclusion|scale-ceiling|parameter-threshold|methodological-prohibition)$"
    ),
    Field(description="Sovereign boundary qualification kind"),
]

BoundaryMode = Annotated[
    str,
    StringConstraints(
        pattern=r"^:boundary\.mode/(existence-proof-only|phenomenological-only|provisional)$"
    ),
    Field(description="Epistemic boundary mode"),
]


class RefinementRecord(InvariantStatic):
    """An immutable audit / hardening refinement pass on a statement."""

    pass_number: int = Field(
        ..., ge=1, description="Sequential refinement pass number"
    )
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

    Represents the atomic reasoned unit (Unit A), pairing a canonical natural language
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


class BoundaryPayload(InvariantStatic):
    """Payload schema for :logic/boundary blocks.

    Represents the sovereign qualifying negation / scope boundary (Unit B),
    decoupled from the positive assertion and linked by target coordinate.
    """

    id: HickeyCoordinate = Field(
        ..., description="Sovereign coordinate for this boundary entity"
    )
    target: HickeyCoordinate = Field(
        ..., description="Target statement or model coordinate this boundary qualifies"
    )
    kind: BoundaryKind = Field(
        ..., description="Category of boundary demarcation"
    )
    negation: str = Field(
        ..., description="Canonical negative proposition or scope exclusion"
    )
    mode: BoundaryMode | None = Field(
        default=None, description="Epistemic qualification mode"
    )
    grounding: list[str] = Field(
        default_factory=list,
        description="Supporting citations or primary corpus anchors",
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
    """Generic OWA payload schema for :chiasm/record blocks.

    Captures bilateral complementary balance across two conjugate axes or poles
    across a defined bridge, scale, or interface.
    Under OWA, axes can be generic (:axis/primary and :axis/conjugate, or arbitrary pairs)
    with optional backward-compatible aliases for slow-mode/fast-mode realizations.
    """

    id: HickeyCoordinate
    coupling_scale: str = Field(
        ..., description="Scale, bridge, or interface across which coupling occurs"
    )
    primary_axis_label: str = Field(
        default="Primary Axis",
        description="Label or descriptor for the primary conjugate axis",
    )
    primary_axis_formulation: str = Field(
        ..., description="Formulation or invariant of the primary axis"
    )
    conjugate_axis_label: str = Field(
        default="Conjugate Axis",
        description="Label or descriptor for the complementary conjugate axis",
    )
    conjugate_axis_formulation: str = Field(
        ..., description="Formulation or exploratory freedom of the conjugate axis"
    )
    synthesis_prose: str = Field(
        ..., description="Natural language synthesis articulating the bilateral balance"
    )

    @classmethod
    def from_slow_fast(
        cls,
        id: HickeyCoordinate,
        coupling_scale: str,
        slow_mode_invariant: str,
        fast_mode_explorer: str,
        synthesis_prose: str,
    ) -> ChiasmPayload:
        """Helper constructor for the slow-mode/fast-mode background realization."""
        return cls(
            id=id,
            coupling_scale=coupling_scale,
            primary_axis_label="Invariant Axis (Slow-Mode Constraint)",
            primary_axis_formulation=slow_mode_invariant,
            conjugate_axis_label="Exploratory Axis (Fast-Mode Degree of Freedom)",
            conjugate_axis_formulation=fast_mode_explorer,
            synthesis_prose=synthesis_prose,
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
