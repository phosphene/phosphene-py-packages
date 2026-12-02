"""
Deductive Guidance Harness & Composable Transformation Pipeline Context Engine.

Adheres to Phosphene Initiative I-012, T-ETR-05, and Candidate OKR O9:
- Queries active operators, non-commuting tensions, and domain schemas from EDN registries.
- Formats structured knowledge optics into rich, high-context prompt enhancements
  for model inductive close-reading, interpolation, AST nanopass rewriting, and generation passes.
- Provides abstract pipeline context chaining: treats context augmentation as composable
  functional transformations over pipeline state.
- Calibrates prompt frames by strata (e.g. cybernetics, evolutionary science)
  injecting precise witness cotexts without ad-hoc heuristic regex scraping.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Union


def parse_edn(text: str) -> Any:
    """
    Lightweight, robust EDN parser for nested maps, vectors, strings, keywords, booleans, and numbers.
    Preserves Open-World Assumption (OWA) by treating unknown symbols or tokens as strings.
    """
    # Strip comments unless inside quotes
    lines = []
    for line in text.splitlines():
        in_str = False
        escape = False
        idx = -1
        for i, char in enumerate(line):
            if char == "\\" and not escape:
                escape = True
                continue
            if char == '"' and not escape:
                in_str = not in_str
            if char == ";" and not in_str:
                idx = i
                break
            escape = False
        if idx != -1:
            line = line[:idx]
        lines.append(line)
    cleaned = "\n".join(lines)

    pos = 0
    length = len(cleaned)

    def skip_ws():
        nonlocal pos
        while pos < length and (cleaned[pos].isspace() or cleaned[pos] == ","):
            pos += 1

    def parse_value():
        skip_ws()
        if pos >= length:
            return None
        c = cleaned[pos]
        if c == "{":
            return parse_map()
        elif c == "[":
            return parse_vector()
        elif c == '"':
            return parse_string()
        elif c == ":":
            return parse_keyword()
        else:
            return parse_token()

    def parse_map():
        nonlocal pos
        pos += 1  # skip '{'
        m = {}
        while True:
            skip_ws()
            if pos >= length:
                raise ValueError("Unterminated map")
            if cleaned[pos] == "}":
                pos += 1
                return m
            k = parse_value()
            skip_ws()
            v = parse_value()
            m[k] = v

    def parse_vector():
        nonlocal pos
        pos += 1  # skip '['
        v = []
        while True:
            skip_ws()
            if pos >= length:
                raise ValueError("Unterminated vector")
            if cleaned[pos] == "]":
                pos += 1
                return v
            item = parse_value()
            v.append(item)

    def parse_string():
        nonlocal pos
        pos += 1  # skip opening "
        chars = []
        while pos < length:
            c = cleaned[pos]
            if c == "\\":
                pos += 1
                if pos < length:
                    chars.append(cleaned[pos])
                    pos += 1
            elif c == '"':
                pos += 1
                return "".join(chars)
            else:
                chars.append(c)
                pos += 1
        raise ValueError("Unterminated string")

    def parse_keyword():
        nonlocal pos
        start = pos
        pos += 1
        while pos < length and not cleaned[pos].isspace() and cleaned[pos] not in ',{}[]"':
            pos += 1
        return cleaned[start:pos]

    def parse_token():
        nonlocal pos
        start = pos
        while pos < length and not cleaned[pos].isspace() and cleaned[pos] not in ',{}[]"':
            pos += 1
        tok = cleaned[start:pos]
        if tok == "true":
            return True
        elif tok == "false":
            return False
        elif tok == "nil":
            return None
        try:
            if "." in tok or "e" in tok or "E" in tok:
                return float(tok)
            return int(tok)
        except ValueError:
            return tok

    skip_ws()
    return parse_value()


def load_registry(source: Union[str, Path, Dict[str, Any]]) -> Dict[str, Any]:
    """Loads an EDN registry from a file path, string, or returns existing dict."""
    if isinstance(source, (str, Path)):
        p = Path(source)
        if p.exists() and p.is_file():
            return parse_edn(p.read_text(encoding="utf-8"))
        elif isinstance(source, str) and ("{" in source):
            return parse_edn(source)
    elif isinstance(source, dict):
        return source
    raise ValueError(f"Unable to load EDN registry from: {source}")


def extract_operators(registry_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Flattens all operators from :registry/operator-clusters into a map of op-id -> op-data."""
    clusters = registry_data.get(":registry/operator-clusters", {})
    operators = {}
    for cluster_id, cluster_data in clusters.items():
        if isinstance(cluster_data, dict):
            ops = cluster_data.get(":operators", {})
            for op_id, op_def in ops.items():
                operators[op_id] = op_def
    return operators


def extract_tensions(registry_data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Returns a map of tension-id -> tension-record."""
    records = registry_data.get(":registry/tension-records", [])
    tensions = {}
    for r in records:
        if isinstance(r, dict) and ":tension/id" in r:
            tensions[r[":tension/id"]] = r
    return tensions


def filter_operators(
    operators: Dict[str, Dict[str, Any]],
    query: Union[Set[str], List[str], str, Callable[[str, Dict[str, Any]], bool], None] = None,
) -> Dict[str, Dict[str, Any]]:
    """Filters operator entities by set/list of IDs, affordance keyword, or predicate."""
    if query is None:
        return operators
    if isinstance(query, (set, list)):
        target_set = set(query)
        return {k: v for k, v in operators.items() if k in target_set}
    if isinstance(query, str) and query.startswith(":"):
        return {k: v for k, v in operators.items() if v.get(":affordance") == query}
    if callable(query):
        return {k: v for k, v in operators.items() if query(k, v)}
    return operators


def filter_tensions(
    tensions: Dict[str, Dict[str, Any]],
    query: Union[Set[str], List[str], str, Callable[[str, Dict[str, Any]], bool], None] = None,
) -> Dict[str, Dict[str, Any]]:
    """Filters tensions by set/list of IDs, non-commuting flag, headword, or predicate."""
    if query is None:
        return tensions
    if query == ":non-commuting" or query == "non-commuting":
        return {k: v for k, v in tensions.items() if v.get(":tension/commutes?") is False}
    if isinstance(query, (set, list)):
        target_set = set(query)
        return {k: v for k, v in tensions.items() if k in target_set}
    if isinstance(query, str):
        if query.startswith(":"):
            return {k: v for k, v in tensions.items() if k == query}
        return {k: v for k, v in tensions.items() if v.get(":tension/headword") == query}
    if callable(query):
        return {k: v for k, v in tensions.items() if query(k, v)}
    return tensions


def _format_witness(w: Dict[str, Any]) -> str:
    source = w.get(":source", "")
    tokens_str = None
    if ":tokens" in w:
        tokens_str = ", ".join(str(t) for t in w[":tokens"])
    elif ":token" in w:
        tokens_str = str(w[":token"])
    elif ":instances" in w:
        tokens_str = "; ".join(str(t) for t in w[":instances"])
    elif ":candidates" in w:
        tokens_str = "; ".join(str(t) for t in w[":candidates"])
    elif ":cotext" in w:
        tokens_str = str(w[":cotext"])
    elif ":chronological-chain" in w:
        tokens_str = " -> ".join(str(t) for t in w[":chronological-chain"])

    lines = [f"- Source: {source}"]
    if tokens_str:
        lines.append(f"  Witness: {tokens_str}")
    return "\n".join(lines)


def _format_local_sense(s: Dict[str, Any]) -> str:
    reg = s.get(":local/registry", ":domain/unspecified")
    if reg.startswith(":"):
        reg = reg[1:]
    sense = s.get(":local/sense", "")
    witness = s.get(":witness")
    wit_suffix = f" (Witness: {witness})" if witness else ""
    return f"  - [{reg}] {sense}{wit_suffix}"


def format_operator_block(op_id: str, op_data: Dict[str, Any]) -> str:
    """Formats an individual operator into a Markdown prompt guidance block."""
    title = op_data.get(":title", op_id.lstrip(":"))
    doc = op_data.get(":doc", "")
    arity = op_data.get(":arity", "")
    affordance = op_data.get(":affordance", "")
    markers = op_data.get(":surface-markers", [])
    witnesses = op_data.get(":empirical-witnesses", [])

    lines = [
        f"#### Operator: `{op_id}` ({title})",
        f"- **Doc**: {doc}",
    ]
    meta_parts = [f"**Arity**: `{arity}`", f"**Affordance**: `{affordance}`"]
    if markers:
        markers_str = " ".join(str(m) for m in markers)
        meta_parts.append(f"**Markers**: `{markers_str}`")
    lines.append("- " + " | ".join(meta_parts))

    if witnesses:
        lines.append("- **Empirical Witnesses**:")
        for w in witnesses:
            formatted_w = _format_witness(w)
            for subline in formatted_w.splitlines():
                lines.append(f"  {subline}")

    return "\n".join(lines) + "\n"


def format_tension_block(ten_id: str, ten_data: Dict[str, Any]) -> str:
    """Formats a semantic tension record into a Markdown prompt guidance block."""
    headword = ten_data.get(":tension/headword", "")
    commutes = "true" if ten_data.get(":tension/commutes?") is True else "false"
    t_type = ten_data.get(":tension/type")
    note = ten_data.get(":tension/note")
    senses = ten_data.get(":tension/local-senses", [])

    lines = [
        f'#### Semantic Tension: `{ten_id}` (Headword: "{headword}")',
    ]
    meta_parts = [f"**Commutes?**: `{commutes}`"]
    if t_type:
        meta_parts.append(f"**Type**: `{t_type}`")
    lines.append("- " + " | ".join(meta_parts))

    if note:
        lines.append(f"- **Epistemic Note**: {note}")

    if senses:
        lines.append("- **Local Senses & Eviction History**:")
        for s in senses:
            lines.append(_format_local_sense(s))

    return "\n".join(lines) + "\n"


def generate_reading_guidance(
    operators: Optional[Dict[str, Dict[str, Any]]] = None,
    tensions: Optional[Dict[str, Dict[str, Any]]] = None,
    stratum: Optional[str] = None,
    focus_headwords: Optional[List[str]] = None,
) -> str:
    """
    Builds a complete inductive close-reading guidance frame.
    """
    sections = []
    header = "## Epistemic Guidance & Knowledge Optics"
    if stratum:
        stratum_clean = stratum.lstrip(":")
        header += f" [{stratum_clean}]"
    sections.append(header)
    sections.append(
        "The following formal operators and non-commuting semantic tensions are calibrated "
        "for this analytical intake pass. When analyzing text, evaluate empirical tokens against "
        "these exact boundaries and record precise witness offsets."
    )

    if focus_headwords:
        hw_str = ", ".join(f"`{h}`" for h in focus_headwords)
        sections.append(f"> **Priority Focus Headwords**: {hw_str}")

    if operators:
        op_lines = ["### Active Lexical Operators\n"]
        for op_id, op_data in operators.items():
            op_lines.append(format_operator_block(op_id, op_data))
        sections.append("\n".join(op_lines).strip())

    if tensions:
        ten_lines = ["### Active Non-Commuting Semantic Tensions\n"]
        for ten_id, ten_data in tensions.items():
            ten_lines.append(format_tension_block(ten_id, ten_data))
        sections.append("\n".join(ten_lines).strip())

    sections.append("---")
    return "\n\n".join(sections)


# --- Abstract Pipeline Context Chaining Protocols ---

ContextEnhancer = Callable[[Dict[str, Any]], Dict[str, Any]]


def init_pipeline_context(
    payload: Any,
    registries: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Initializes an abstract pipeline context state dictionary.
    - payload: Initial artifact, AST, or text string.
    - registries: Dictionary of domain keyword -> parsed EDN registry data.
    - context_blocks: List of formatted string blocks or optics representations.
    - metadata: Extensible map of pipeline stage telemetry, coordinates, and options.
    """
    return {
        "payload": payload,
        "registries": registries or {},
        "context_blocks": [],
        "metadata": metadata or {},
    }


def append_context_block(state: Dict[str, Any], block: str) -> Dict[str, Any]:
    """Appends a non-blank context block to the state dictionary immutably."""
    b_str = str(block).strip() if block else ""
    if not b_str:
        return state
    new_blocks = list(state.get("context_blocks", [])) + [b_str]
    return {**state, "context_blocks": new_blocks}


def render_pipeline_prompt(
    state: Dict[str, Any],
    header: str = "## Pipeline Execution Context",
    payload_header: str = "### Input Payload",
    delimiter: str = "\n\n",
) -> str:
    """Assembles all accumulated context blocks and attaches the active payload into a prompt."""
    blocks = state.get("context_blocks", [])
    payload = state.get("payload")
    sections = []
    if header and header.strip():
        sections.append(header.strip())
    if blocks:
        sections.append(delimiter.join(blocks))
    if payload is not None and str(payload).strip():
        sections.append(f"{payload_header}\n\n{payload}")
    return delimiter.join(sections)


def with_reading_guidance(guidance_opts: Dict[str, Any]) -> ContextEnhancer:
    """Pipeline enhancer: queries operators & tensions from state's registries and appends reading guidance."""
    def _enhancer(state: Dict[str, Any]) -> Dict[str, Any]:
        registries = state.get("registries", {})
        ops_reg = registries.get(":domain/lexical-operators")
        ten_reg = registries.get(":domain/semantic-tensions")

        all_ops = extract_operators(ops_reg) if ops_reg else {}
        all_tens = extract_tensions(ten_reg) if ten_reg else {}

        selected_ops = (
            filter_operators(all_ops, guidance_opts["operators"])
            if "operators" in guidance_opts
            else all_ops
        )
        selected_tens = (
            filter_tensions(all_tens, guidance_opts["tensions"])
            if "tensions" in guidance_opts
            else filter_tensions(all_tens, ":non-commuting")
        )

        opts = dict(guidance_opts)
        opts["operators"] = selected_ops
        opts["tensions"] = selected_tens
        block = generate_reading_guidance(
            operators=opts.get("operators"),
            tensions=opts.get("tensions"),
            stratum=opts.get("stratum"),
            focus_headwords=opts.get("focus_headwords"),
        )
        return append_context_block(state, block)

    return _enhancer


def with_ast_nanopass_guidance(
    target_coordinate: Optional[Any] = None,
    invariants: Optional[List[str]] = None,
    allowed_mutations: Optional[List[str]] = None,
    grammar_fences: Optional[List[str]] = None,
) -> ContextEnhancer:
    """Pipeline enhancer: injects structural AST transformation constraints and coordinate boundaries."""
    def _enhancer(state: Dict[str, Any]) -> Dict[str, Any]:
        lines = ["### Monotonic AST Nanopass Constraints\n"]
        if target_coordinate is not None:
            lines.append(f"- **Target Coordinate**: `{target_coordinate}`")
        if invariants:
            lines.append("- **Structural Invariants**:")
            for inv in invariants:
                lines.append(f"  * {inv}")
        if allowed_mutations:
            lines.append("- **Permitted Mutations**:")
            for mut in allowed_mutations:
                lines.append(f"  * {mut}")
        if grammar_fences:
            fence_str = ", ".join(f"`{f}`" for f in grammar_fences)
            lines.append(f"- **Active Island Fences**: {fence_str}")

        lines.append("\nSurrounding unmodeled nodes, prose, and metadata must remain 100% bitwise immutable.")
        return append_context_block(state, "\n".join(lines))

    return _enhancer


def with_custom_context(title: str, body: str) -> ContextEnhancer:
    """Pipeline enhancer: appends an arbitrary title and body block to context."""
    def _enhancer(state: Dict[str, Any]) -> Dict[str, Any]:
        return append_context_block(state, f"### {title}\n\n{body}")

    return _enhancer


def chain_pipeline_context(
    state: Dict[str, Any],
    *enhancers: ContextEnhancer,
) -> Dict[str, Any]:
    """Transducer/reducer executing an ordered chain of context enhancers over state."""
    curr = state
    for enhancer in enhancers:
        curr = enhancer(curr)
    return curr
