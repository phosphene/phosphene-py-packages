"""Observational query lenses and post-hoc diagnostics for phosphene.stanza.

Zero Gating Architecture under the Open-World Assumption (OWA):
- phosphene.stanza NEVER gates execution or rejects model outputs.
- All model outputs are valid outputs first and foremost.
- Stanza parses and provides queryable AST lenses (extractors, observers, and optional diagnostics).
- Task-specific conventions (e.g. unabridged quotes in close reading, antecedent grounding in science)
  are prompt directives, style recipes, or multi-turn follow-up opportunities—NEVER runtime gates.

All lens functions are pure: AST / doc_text in -> Telemetry / QueryResult out.
Zero disk I/O, zero network, zero mutable state.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import Field

from phosphene.stanza.close_read import CoordinateIndex
from phosphene.stanza.core import InvariantStatic


class Observation(InvariantStatic):
    """An observational diagnostic or structural descriptor extracted from text.

    NEVER gates, halts, rejects, or fails execution. Used purely for query lenses,
    downstream filtering, or multi-turn conversational follow-up.
    """

    lens_id: str = Field(..., description="Identifier of the query lens (:lens/...)")
    coordinate: str | None = Field(
        default=None, description="Hickey coordinate of observed block or slot"
    )
    summary: str = Field(
        ..., description="Neutral observational finding or property"
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentAuditReport(InvariantStatic):
    """Observational query report across document blocks.

    Reports findings without any boolean pass/fail gate or execution block.
    """

    observations: list[Observation] = Field(
        default_factory=list, description="Observational findings"
    )
    applied_lenses: list[str] = Field(
        default_factory=list, description="List of lens IDs applied"
    )


# ---------------------------------------------------------------------------
# Post-Hoc Query Lenses (Pure Observability, Zero Gating)
# ---------------------------------------------------------------------------


def lens_close_reading_ellipses(
    doc_text: str, index: CoordinateIndex
) -> list[Observation]:
    """Observational Lens: Notes whether verbatim passages contain elision markers ('...' or '…').

    Used by close-reading recipes for multi-turn follow-up if unabridged text is desired.
    Does NOT gate or reject the document.
    """
    findings: list[Observation] = []
    verbatim_pattern = re.compile(
        r"""(?:###\s+[^\n]*Verbatim[^\n]*\n(?:<!--[^\n]*-->\n)?(?:[^\n]*\n)*?>\s*(.*?)(?=\n\n|\n[#<`]|\Z))""",
        re.DOTALL,
    )
    for m in verbatim_pattern.finditer(doc_text):
        content = m.group(1)
        has_ellipsis = "..." in content or "…" in content
        if has_ellipsis:
            coord_m = re.search(
                r"(:cr\.[a-z0-9_.-]+(?:/[a-z0-9_.-]+)?)", m.group(0)
            )
            coord = coord_m.group(1) if coord_m else None
            findings.append(
                Observation(
                    lens_id=":lens/verbatim-contains-ellipsis",
                    coordinate=coord,
                    summary="Verbatim block contains ellipsis marker; multi-turn expansion may follow.",
                    metadata={"snippet": content[:80]},
                )
            )
    return findings


def lens_statement_grounding(
    doc_text: str, index: CoordinateIndex
) -> list[Observation]:
    """Observational Lens: Observes antecedent references and grounding citations in logic statements."""
    findings: list[Observation] = []
    stmt_pattern = re.compile(
        r"""\{:statement/id\s+([:][a-z0-9_.-]+(?:/[a-z0-9_.-]+)?)(.*?)\}""",
        re.DOTALL,
    )
    for m in stmt_pattern.finditer(doc_text):
        coord = m.group(1)
        body = m.group(2)
        has_antecedents = ":statement/antecedents" in body and "[" in body
        has_grounding = ":statement/grounding" in body or ":grounding" in body
        findings.append(
            Observation(
                lens_id=":lens/statement-grounding-profile",
                coordinate=coord,
                summary="Observed statement coordinate profile.",
                metadata={
                    "has_antecedents": has_antecedents,
                    "has_grounding": has_grounding,
                },
            )
        )
    return findings


def lens_chiasm_structure(
    doc_text: str, index: CoordinateIndex
) -> list[Observation]:
    """Observational Lens: Inspects chiasmic structures and custom open-world keys."""
    findings: list[Observation] = []
    chiasm_pattern = re.compile(
        r"""\{:chiasm/id\s+([:][a-z0-9_.-]+(?:/[a-z0-9_.-]+)?)(.*?)\}""",
        re.DOTALL,
    )
    for m in chiasm_pattern.finditer(doc_text):
        coord = m.group(1)
        body = m.group(2)
        has_axes = ":chiasm/axes" in body
        findings.append(
            Observation(
                lens_id=":lens/chiasm-structure",
                coordinate=coord,
                summary=f"Observed chiasm block {coord}.",
                metadata={"has_axes": has_axes, "raw_snippet": m.group(0)[:120]},
            )
        )
    return findings


# ---------------------------------------------------------------------------
# Lens Registry & Audit Runner (Zero Gating)
# ---------------------------------------------------------------------------

QUERY_LENSES = {
    ":lens/verbatim-contains-ellipsis": lens_close_reading_ellipses,
    ":lens/statement-grounding-profile": lens_statement_grounding,
    ":lens/chiasm-structure": lens_chiasm_structure,
}


def audit_document(
    doc_text: str,
    index: CoordinateIndex | None = None,
    lens_ids: list[str] | None = None,
) -> DocumentAuditReport:
    """Pure function: runs observational query lenses across a document.

    NEVER gates or blocks. Emits purely informative observations for downstream use.
    """
    if index is None:
        index = CoordinateIndex.build(doc_text)

    selected_ids = lens_ids or list(QUERY_LENSES.keys())
    all_observations: list[Observation] = []
    applied: list[str] = []

    for lid in selected_ids:
        fn = QUERY_LENSES.get(lid)
        if fn:
            applied.append(lid)
            all_observations.extend(fn(doc_text, index))

    return DocumentAuditReport(
        observations=all_observations,
        applied_lenses=applied,
    )
