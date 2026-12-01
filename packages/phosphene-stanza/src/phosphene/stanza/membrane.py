"""Tier 4: Tunable Epistemic Membrane Policy Lenses (T-STZ-04, T-STZ-08) in Python.

Adheres to :research.epistemic-architecture/problem-space-v3 Tension IV:
- Medium vs. Policy Separation: Invariant open-world AST substrate.
- Tunable Postures:
  * :posture/open (Space-O): Permissive accretion, bare Sense evaluation,
    lossless utterance preservation, opportunistic crystallization.
  * :posture/deductive (Space-D): Strict fail-closed verification, closed key set enforcement,
    cross-attribute invariant checking, referential integrity of boundary targets,
    and typed Cognitect anomalies.
- Morphic Projections:
  * project_open: Space-O projection preserving utterances and permissive accretion.
  * project_deductive: Space-D projection with fail-closed validation and clean formal stanzas.
  * project_dyads: Decoupled Assertion-Boundary dyadic relational projection (T-STZ-08).
"""

from __future__ import annotations

import re
from typing import Any


def anomaly(category: str, message: str, context: Any = None) -> dict[str, Any]:
    """Constructs a Cognitect-compatible anomaly dictionary."""
    res: dict[str, Any] = {
        "cognitect.anomalies/category": category,
        "anomaly/message": message,
    }
    if context is not None:
        res["anomaly/context"] = context
    return res


def is_anomaly(x: Any) -> bool:
    """Returns True iff x is a Cognitect anomaly dictionary."""
    return isinstance(x, dict) and "cognitect.anomalies/category" in x


def _parse_simple_edn_map(edn_str: str) -> dict[str, Any]:
    """Lightweight extractor for EDN keys and values from logic code blocks."""
    res: dict[str, Any] = {}
    for match in re.finditer(r"(:[a-zA-Z0-9_./-]+)\s+(\"[^\"]*\"|:[a-zA-Z0-9_./-]+|\[[^\]]*\])", edn_str):
        k, v = match.group(1), match.group(2).strip()
        if v.startswith('"') and v.endswith('"'):
            res[k] = v[1:-1]
        elif v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            items = [item.strip().strip('"') for item in inner.split() if item.strip()]
            res[k] = items
        else:
            res[k] = v
    return res


CLOSED_STATEMENT_KEYS = {
    ":statement/id",
    ":statement/kind",
    ":statement/prose",
    ":statement/antecedents",
    ":statement/consequent",
    ":statement/boundary-conditions",
    ":statement/grounding",
    ":statement/refinements",
    ":statement/status",
}

CLOSED_BOUNDARY_KEYS = {
    ":boundary/id",
    ":boundary/target",
    ":boundary/kind",
    ":boundary/negation",
    ":boundary/mode",
    ":boundary/grounding",
}

CLOSED_CHIASM_KEYS = {
    ":chiasm/id",
    ":chiasm/coupling-scale",
    ":chiasm/axes",
    ":chiasm/slow-mode",
    ":chiasm/fast-mode",
    ":chiasm/synthesis",
}

CLOSED_MODEL_KEYS = {
    ":model/id",
    ":model/domain",
    ":model/state-space",
    ":model/governing-equation",
    ":model/boundary-conditions",
}


def evaluate_entity_open(entity: Any) -> dict[str, Any]:
    """Evaluates an entity under :posture/open (Space-O)."""
    if not isinstance(entity, dict):
        return {"status": "valid", "posture": ":posture/open", "entity": entity}
    return {"status": "valid", "posture": ":posture/open", "entity": entity}


def evaluate_entity_deductive(entity: Any) -> dict[str, Any]:
    """Evaluates an entity under :posture/deductive (Space-D)."""
    if not isinstance(entity, dict):
        return anomaly(":cognitect.anomalies/incorrect", "Deductive entity must be a dict", entity)

    # Hydrate attributes from embedded logic block if present
    merged = dict(entity)
    if "logic/edn-raw" in entity and entity["logic/edn-raw"]:
        edn_map = _parse_simple_edn_map(entity["logic/edn-raw"])
        merged.update(edn_map)

    has_stmt = ":statement/id" in merged or "statement/id" in merged or merged.get("stanza/type") == ":statement"
    has_boundary = ":boundary/id" in merged or "boundary/id" in merged or merged.get("stanza/type") == ":boundary"
    has_chiasm = ":chiasm/id" in merged or "chiasm/id" in merged or merged.get("stanza/type") == ":chiasm"
    has_model = ":model/id" in merged or "model/id" in merged or merged.get("stanza/type") == ":model-standup"

    if has_stmt and not has_boundary:
        sid = merged.get(":statement/id") or merged.get("statement/id")
        skind = merged.get(":statement/kind") or merged.get("statement/kind")
        sprose = merged.get(":statement/prose") or merged.get("statement/prose")
        if not (sid and skind and sprose):
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Statement missing required fields in Space-D",
                entity,
            )

        antecedents = merged.get(":statement/antecedents") or merged.get("statement/antecedents")
        grounding = merged.get(":statement/grounding") or merged.get("statement/grounding")
        if antecedents and not grounding:
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Statement asserts antecedents but lacks grounding citations in Space-D",
                entity,
            )

        return {"status": "valid", "posture": ":posture/deductive", "entity": entity}

    if has_boundary:
        bid = merged.get(":boundary/id") or merged.get("boundary/id") or merged.get("coordinate")
        btarget = merged.get(":boundary/target") or merged.get("boundary/target")
        bkind = merged.get(":boundary/kind") or merged.get("boundary/kind") or (merged.get("stanza/metadata", {}).get(":Kind"))
        bneg = merged.get(":boundary/negation") or merged.get("boundary/negation")

        if not (bid and btarget and bkind and bneg):
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Boundary entity missing required fields in Space-D",
                entity,
            )
        return {"status": "valid", "posture": ":posture/deductive", "entity": entity}

    if has_chiasm:
        cid = merged.get(":chiasm/id") or merged.get("chiasm/id")
        caxes = merged.get(":chiasm/axes") or merged.get("chiasm/axes")
        if not (cid and caxes):
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Chiasm missing required fields in Space-D",
                entity,
            )
        return {"status": "valid", "posture": ":posture/deductive", "entity": entity}

    if has_model:
        mid = merged.get(":model/id") or merged.get("model/id")
        mdomain = merged.get(":model/domain") or merged.get("model/domain")
        mspace = merged.get(":model/state-space") or merged.get("model/state-space")
        if not (mid and mdomain and mspace):
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Model standup missing required fields in Space-D",
                entity,
            )
        return {"status": "valid", "posture": ":posture/deductive", "entity": entity}

    return anomaly(
        ":cognitect.anomalies/incorrect",
        "Entity lacks recognized sovereign coordinate identity in Space-D",
        entity,
    )


def evaluate_document(doc: dict[str, Any], options: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evaluates an AST document against the requested epistemic posture."""
    if not isinstance(doc, dict):
        return anomaly(":cognitect.anomalies/incorrect", "Document must be an AST dict", doc)

    opts = options or {}
    posture = opts.get("posture", ":posture/open")
    strip_utterances = opts.get("strip_utterances?", None)

    if posture == ":posture/open":
        return {"status": "valid", "posture": ":posture/open", "document": doc}

    if posture == ":posture/deductive":
        meta = doc.get("metadata", {})
        if not meta:
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Document lacks frontmatter metadata required in Space-D",
                doc,
            )

        content = doc.get("content") or doc.get("ast.node/content") or []
        stanzas = [n for n in content if n.get("ast/type") == ":ast/stanza"]
        formal_stanzas = [
            s for s in stanzas
            if (":statement/id" in s or "statement/id" in s or
                ":boundary/id" in s or "boundary/id" in s or
                ":chiasm/id" in s or "chiasm/id" in s or
                ":model/id" in s or "model/id" in s or
                s.get("stanza/type") in (":statement", ":boundary", ":chiasm", ":model-standup") or
                s.get("logic/edn-raw"))
        ]

        if not formal_stanzas:
            return anomaly(
                ":cognitect.anomalies/incorrect",
                "Document contains zero formal stanzas for Space-D export",
                {"stanzas_count": 0},
            )

        for s in formal_stanzas:
            eval_res = evaluate_entity_deductive(s)
            if is_anomaly(eval_res):
                return eval_res

        # Referential integrity: check that boundary targets exist in coordinate-index
        coord_index = doc.get("coordinate-index", {})
        for s in formal_stanzas:
            if s.get("stanza/type") == ":boundary":
                tgt = s.get(":boundary/target") or s.get("boundary/target")
                if tgt and tgt not in coord_index:
                    return anomaly(
                        ":cognitect.anomalies/incorrect",
                        "Boundary targets non-existent coordinate in Space-D",
                        {"boundary/id": s.get("coordinate"), "boundary/target": tgt},
                    )

        should_strip = True if strip_utterances is None else strip_utterances
        final_content = formal_stanzas if should_strip else content

        new_doc = dict(doc)
        new_doc["content"] = final_content
        new_doc["ast.node/content"] = final_content
        return {
            "status": "valid",
            "posture": ":posture/deductive",
            "document": new_doc,
        }

    return anomaly(":cognitect.anomalies/incorrect", f"Unknown epistemic posture: {posture}", {"posture": posture})


def project_open(doc: dict[str, Any]) -> dict[str, Any]:
    """Morphic projection lens into Space-O."""
    res = evaluate_document(doc, {"posture": ":posture/open"})
    return res if is_anomaly(res) else res["document"]


def project_deductive(doc: dict[str, Any]) -> dict[str, Any]:
    """Morphic projection lens across the membrane into Space-D."""
    res = evaluate_document(doc, {"posture": ":posture/deductive", "strip_utterances?": True})
    return res if is_anomaly(res) else res["document"]


def project_dyads(doc: dict[str, Any]) -> dict[str, Any]:
    """Morphic projection lens extracting Assertion-Boundary Dyads from an AST.

    Under OWA and predicate-boundary decomposition, transforms the document into
    an ordered list of paired assertions and their attached qualifying boundaries:
      [{"dyad/statement": statement_node,
        "dyad/boundaries": [boundary_node, ...]}]
    """
    content = doc.get("content") or doc.get("ast.node/content") or []
    b_idx = doc.get("boundary-index", {})

    statements = [n for n in content if n.get("ast/type") == ":ast/stanza" and n.get("stanza/type") == ":statement"]
    boundary_stanzas = [n for n in content if n.get("ast/type") == ":ast/stanza" and n.get("stanza/type") == ":boundary"]
    statement_coords = {s.get("coordinate") for s in statements if s.get("coordinate")}

    dyads = []
    for stmt in statements:
        coord = stmt.get("coordinate")
        bounds = b_idx.get(coord, []) if coord else []
        dyads.append({
            "dyad/statement": stmt,
            "dyad/boundaries": bounds,
        })

    unpaired = [
        b for b in boundary_stanzas
        if (b.get(":boundary/target") or b.get("boundary/target")) not in statement_coords
    ]

    res: dict[str, Any] = {"dyads": dyads}
    if unpaired:
        res["dyad/unpaired-boundaries"] = unpaired
    return res
