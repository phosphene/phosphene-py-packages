"""Refinement, counterexample generation, and surgical patching for phosphene.stanza.

Enables targeted coordinate replacement and post-hoc refinement without gating or discarding model outputs.

HYBRID OWA REFINEMENT ARCHITECTURE:
- OWA by default: all initial model outputs are ingested unconditionally as valid empirical material.
- Post-hoc analysis evaluates outputs against structural/semantic recipes without blocking execution.
- When recipes identify opportunities for refinement (e.g. expanding an elided quote, grounding an antecedent),
  the system generates targeted modification queries (counterexamples / repair directives).
- Subagent or subsequent turns execute surgical modifications on specific target coordinates via tree zipper
  mutation (`patch_coordinate_subtree`) and round-trip re-projection (`unform_document`),
  preserving full reasoning quality on the first pass and confining retry loops strictly to isolated coordinate patches.
"""

from __future__ import annotations

import re
from typing import Any, Callable

from pydantic import Field

from phosphene.stanza.close_read import CoordinateIndex
from phosphene.stanza.core import InvariantStatic
from phosphene.stanza.predicates import DocumentAuditReport, Observation
from phosphene.stanza.grammar import parse_document
from phosphene.stanza.lens import unform_document
from phosphene.stanza.zipper import update_ast_subtree


class ModificationQuery(InvariantStatic):
    """A targeted modification query derived from a post-hoc recipe observation.

    Used to prompt a model or subagent for a focused, localized patch without
    discarding the initial response or re-generating the entire document.
    """

    target_coordinate: str | None = Field(
        default=None, description="Hickey coordinate of block requiring modification"
    )
    lens_id: str = Field(..., description="Query lens identifier (:lens/...)")
    summary: str = Field(..., description="Actionable diagnosis of observed recipe delta")
    observed_snippet: str | None = Field(
        default=None, description="Concrete snippet demonstrating the current state"
    )
    directive: str = Field(
        ..., description="Specific, localized instruction for the modification query"
    )
    rendered_prompt: str = Field(
        ..., description="Complete prompt text ready for a targeted refinement turn"
    )


class PatchResult(InvariantStatic):
    """Result of applying a targeted block patch to a document."""

    success: bool
    target_coordinate: str
    patched_doc: str
    message: str


def generate_modification_queries(
    audit_report: DocumentAuditReport,
) -> list[ModificationQuery]:
    """Pure function: transforms post-hoc recipe observations into actionable modification queries.

    Filters and transforms structural and semantic recipe deltas post-hoc, enabling targeted
    modification loops while preserving 100% of the first-pass reasoning text.
    """
    queries: list[ModificationQuery] = []
    for obs in audit_report.observations:
        coord = obs.coordinate or ":doc/global"
        lens_id = obs.lens_id

        if lens_id == ":lens/verbatim-contains-ellipsis":
            snippet = obs.metadata.get("snippet", "")
            directive = (
                "Provide the complete, unabridged source excerpt without ellipsis ('...' or '…'). "
                "Emit ONLY the replacement markdown section for this coordinate."
            )
            prompt = (
                f"### Asynchronous Counterexample Refinement Directive\n\n"
                f"**Target Coordinate:** `{coord}`\n"
                f"**Recipe Delta:** Verbatim block contains elision markers.\n"
                f"**Observed Passage:**\n> {snippet}\n\n"
                f"**Instruction:** {directive}\n"
            )
            queries.append(
                ModificationQuery(
                    target_coordinate=coord,
                    lens_id=lens_id,
                    summary=obs.summary,
                    observed_snippet=snippet,
                    directive=directive,
                    rendered_prompt=prompt,
                )
            )

        elif lens_id == ":lens/statement-grounding-profile":
            has_ant = obs.metadata.get("has_antecedents", False)
            has_gnd = obs.metadata.get("has_grounding", False)
            if has_ant and not has_gnd:
                directive = (
                    "Statement asserts antecedent coordinates but lacks empirical grounding references. "
                    "Supply supporting citation anchors via `:statement/grounding [...]`."
                )
                prompt = (
                    f"### Asynchronous Counterexample Refinement Directive\n\n"
                    f"**Target Coordinate:** `{coord}`\n"
                    f"**Recipe Delta:** Antecedent assertion without empirical grounding anchors.\n\n"
                    f"**Instruction:** {directive}\n"
                )
                queries.append(
                    ModificationQuery(
                        target_coordinate=coord,
                        lens_id=lens_id,
                        summary="Statement declares antecedents without grounding references.",
                        observed_snippet=None,
                        directive=directive,
                        rendered_prompt=prompt,
                    )
                )

    return queries


def audit_ast(ast_doc: dict[str, Any]) -> dict[str, Any]:
    """Inspects conformed AST document nodes and emits post-hoc observations under OWA."""
    content = ast_doc.get("content") or ast_doc.get("ast.node/content") or []
    observations = []
    for node in content:
        if isinstance(node, dict) and (":statement/id" in node or "coordinate" in node):
            coord = node.get("coordinate") or node.get(":statement/id")
            edn_raw = node.get("logic/edn-raw", "")
            has_ant = ":statement/antecedents" in edn_raw or ":statement/antecedents" in node
            has_gnd = ":statement/grounding" in edn_raw or ":statement/grounding" in node
            observations.append({
                "lens/id": ":lens/statement-profile",
                "coordinate": coord,
                "has-antecedents?": has_ant,
                "has-grounding?": has_gnd,
            })
    return {
        "status": "valid",
        "observations": observations,
    }


def patch_coordinate_subtree(
    ast_doc: dict[str, Any],
    target_coordinate: str,
    updater_fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    """Surgically updates a target coordinate subtree in an AST using the tree zipper."""
    return update_ast_subtree(ast_doc, target_coordinate, updater_fn)


def apply_refinement_patch(
    doc_or_text: str | dict[str, Any],
    target_coordinate: str,
    updater_fn: Callable[[dict[str, Any]], dict[str, Any]],
) -> dict[str, Any]:
    """End-to-end refinement pass:

    1. Parses Markdown string to AST if string provided, or takes AST directly.
    2. Surgically patches target coordinate via zipper cursor.
    3. Serializes back to Markdown via bidirectional lens.
    """
    ast = parse_document(doc_or_text) if isinstance(doc_or_text, str) else doc_or_text
    patched_ast = patch_coordinate_subtree(ast, target_coordinate, updater_fn)
    return {
        "ast": patched_ast,
        "text": unform_document(patched_ast),
    }


def apply_block_patch(
    doc_text: str,
    target_coordinate: str,
    replacement_content: str,
    index: CoordinateIndex | None = None,
) -> PatchResult:
    """Pure function: replaces the exact delimited block matching target_coordinate.

    Preserves 100% of the surrounding document text, headings, and expository framing.
    Zero disk I/O, zero network, zero side effects.
    """
    if index is None:
        index = CoordinateIndex.build(doc_text)

    # 1. Search for fenced code block containing the coordinate
    pattern = re.compile(
        rf"""(```[a-z0-9_:/-]*\n[^\n]*?{re.escape(target_coordinate)}[^\n]*?\n.*?```)""",
        re.DOTALL,
    )
    m = pattern.search(doc_text)
    if m:
        start, end = m.span()
        patched = (
            doc_text[:start]
            + f"```clojure:logic/patched\n{{{replacement_content.strip()}}}\n```"
            + doc_text[end:]
        )
        return PatchResult(
            success=True,
            target_coordinate=target_coordinate,
            patched_doc=patched,
            message=f"Successfully patched block {target_coordinate}",
        )

    # 2. Search for verbatim or section block containing the coordinate
    section_pattern = re.compile(
        rf"""(###[^\n]*?{re.escape(target_coordinate)}[^\n]*?\n.*?(?=\n###|\Z))""",
        re.DOTALL,
    )
    sm = section_pattern.search(doc_text)
    if sm:
        start, end = sm.span()
        patched = (
            doc_text[:start]
            + replacement_content.strip()
            + "\n\n"
            + doc_text[end:]
        )
        return PatchResult(
            success=True,
            target_coordinate=target_coordinate,
            patched_doc=patched,
            message=f"Successfully patched section {target_coordinate}",
        )

    return PatchResult(
        success=False,
        target_coordinate=target_coordinate,
        patched_doc=doc_text,
        message=f"Coordinate {target_coordinate} not found in document",
    )
