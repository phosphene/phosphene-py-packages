"""Pure functional public science markdown formatter for phosphene.stanza.

Adheres strictly to the InstructionFormatter protocol pattern:
    pure function: structured statement / payload in -> deterministic text out.
Zero disk I/O, zero network, deterministic output under the Open-World Assumption (OWA).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from phosphene.stanza.statements import (
    ChiasmPayload,
    ModelStandupPayload,
    SexpPayload,
    StatementPayload,
)

PayloadType = StatementPayload | SexpPayload | ChiasmPayload | ModelStandupPayload


@runtime_checkable
class InstructionFormatter(Protocol):
    """Protocol for instruction and structured text formatters."""

    def format(self, payload: PayloadType) -> str:
        """Format an input payload into deterministic text."""
        ...


class PublicScienceMarkdownFormatter:
    """Pure functional formatter projecting statements into standard Markdown.

    Emits clean, human-readable Markdown with embedded S-expressions and
    EDN logic statements in standard fenced code blocks (no synthetic :::).
    """

    def format(self, payload: PayloadType) -> str:
        """Dispatcher conforming to InstructionFormatter protocol."""
        if isinstance(payload, StatementPayload):
            return self.format_statement(payload)
        if isinstance(payload, SexpPayload):
            return self.format_sexp(payload)
        if isinstance(payload, ChiasmPayload):
            return self.format_chiasm(payload)
        if isinstance(payload, ModelStandupPayload):
            return self.format_model_standup(payload)
        msg = f"Unsupported payload type: {type(payload)}"
        raise TypeError(msg)

    def format_statement(self, stmt: StatementPayload) -> str:
        """Format a StatementPayload into a dual-readable markdown block."""
        lines = [
            f"> **Statement ({stmt.id})** [{stmt.kind}]:",
            f"> {stmt.prose}",
            "",
            "```clojure:logic/statement",
            f"{{:statement/id {stmt.id}",
            f" :statement/kind {stmt.kind}",
            f' :statement/prose "{stmt.prose}"',
        ]

        if stmt.antecedents:
            ants = " ".join(stmt.antecedents)
            lines.append(f" :statement/antecedents [{ants}]")

        if stmt.consequent:
            lines.append(f" :statement/consequent {stmt.consequent}")

        if stmt.boundary_conditions:
            b_items = " ".join(
                f":{k} {v}" for k, v in stmt.boundary_conditions.items()
            )
            lines.append(f" :statement/boundary-conditions {{{b_items}}}")

        if stmt.grounding_citations:
            cits = " ".join(f'"{c}"' for c in stmt.grounding_citations)
            lines.append(f" :statement/grounding [{cits}]")

        if stmt.refinements:
            lines.append(" :statement/refinements")
            lines.append(" [")
            for ref in stmt.refinements:
                patches = " ".join(f'"{p}"' for p in ref.patch)
                lines.append(
                    f"  {{:pass {ref.pass_number} "
                    f":status :{ref.status} "
                    f':criticism "{ref.criticism}" '
                    f":patch [{patches}]}}"
                )
            lines.append(" ]")

        lines.append("}")
        lines.append("```")
        return "\n".join(lines)

    def format_sexp(self, sexp: SexpPayload) -> str:
        """Format an SexpPayload into an embedded clojure fenced block."""
        lines = [
            f"```clojure:logic/sexp ; id: {sexp.id} target: {sexp.eval_target}",
            sexp.expression.strip(),
            "```",
        ]
        return "\n".join(lines)

    def format_chiasm(self, chiasm: ChiasmPayload) -> str:
        """Format a ChiasmPayload into a generic bilateral balance table."""
        inv_header = chiasm.primary_axis_label
        exp_header = chiasm.conjugate_axis_label
        lines = [
            f"#### Bilateral Balance ({chiasm.id}) — {chiasm.coupling_scale}",
            "",
            f"| {inv_header} | {exp_header} |",
            "| :--- | :--- |",
            f"| {chiasm.primary_axis_formulation} | {chiasm.conjugate_axis_formulation} |",
            "",
            f"**Synthesis:** {chiasm.synthesis_prose}",
            "",
            "```clojure:logic/chiasm",
            f"{{:chiasm/id {chiasm.id}",
            f' :chiasm/coupling-scale "{chiasm.coupling_scale}"',
            f" :chiasm/axes [[:axis/primary \"{chiasm.primary_axis_formulation}\"]",
            f"               [:axis/conjugate \"{chiasm.conjugate_axis_formulation}\"]]}}",
            "```",
        ]
        return "\n".join(lines)

    def format_model_standup(self, standup: ModelStandupPayload) -> str:
        """Format a ModelStandupPayload enforcing definitory stand-up first."""
        lines = [
            f"### Model Stand-Up: `{standup.id}` ({standup.domain})",
            "",
            f"- **State Space:** {standup.state_space}",
            f"- **Governing Equation:** `{standup.governing_equation}`",
            f"- **Boundary Limits:** {standup.boundary_conditions}",
        ]
        if standup.precursors:
            precs = ", ".join(standup.precursors)
            lines.append(f"- **Precursors (in native terms):** {precs}")

        lines.extend(
            [
                "",
                "```clojure:logic/model-standup",
                f"{{:model/id {standup.id}",
                f" :model/domain {standup.domain}",
                f' :model/state-space "{standup.state_space}"',
                f' :model/governing-equation "{standup.governing_equation}"',
                f' :model/boundary-conditions "{standup.boundary_conditions}"}}',
                "```",
            ]
        )
        return "\n".join(lines)
