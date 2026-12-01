"""Tests for Tier 5: Zipper Refinement Pipeline Integration in Python."""

from __future__ import annotations

from phosphene.stanza.grammar import parse_document
from phosphene.stanza.membrane import evaluate_document, is_anomaly
from phosphene.stanza.refinement import (
    apply_refinement_patch,
    audit_ast,
)

SAMPLE_MARKDOWN = """---
uri: stanza/sample
title: Test Document
status: provisional
tags: [unit-test, grammar]
---

# Section Zero

Introductory paragraph with unstructured prose.

<a id="stmt-001"></a>
### STMT-001: Epistemic Generalization (`:stmt.test/sample-ceiling`)
* **Coordinate:** `:stmt.test/sample-ceiling`
* **Kind:** `:epistemic/generalization`

```clojure:logic/statement
{:statement/id :stmt.test/sample-ceiling
 :statement/kind :epistemic/generalization
 :statement/prose "Test assertion."
 :statement/antecedents [:obs.bio/antecedent]}
```

Trailing prose remarks and ad-hoc author notes."""


def test_end_to_end_refinement_pipeline() -> None:
    ast = parse_document(SAMPLE_MARKDOWN)

    # 1. Open posture accepts ungrounded document; deductive posture rejects it
    res_o = evaluate_document(ast, {"posture": ":posture/open"})
    assert not is_anomaly(res_o)
    assert res_o["status"] == "valid"

    res_d_initial = evaluate_document(ast, {"posture": ":posture/deductive"})
    assert is_anomaly(res_d_initial)

    # 2. Audit AST detects ungrounded antecedent
    audit = audit_ast(ast)
    assert audit["status"] == "valid"
    assert len(audit["observations"]) == 1
    obs = audit["observations"][0]
    assert obs["coordinate"] == ":stmt.test/sample-ceiling"
    assert obs["has-antecedents?"] is True
    assert obs["has-grounding?"] is False

    # 3. Apply targeted refinement patch via tree zipper
    def updater(node: dict) -> dict:
        new_node = dict(node)
        new_node["logic/edn-raw"] = """{:statement/id :stmt.test/sample-ceiling
 :statement/kind :epistemic/generalization
 :statement/prose "Test assertion."
 :statement/antecedents [:obs.bio/antecedent]
 :statement/grounding ["Vital Question, p. 75"]}
"""
        return new_node

    patch_res = apply_refinement_patch(ast, ":stmt.test/sample-ceiling", updater)
    patched_ast = patch_res["ast"]
    patched_text = patch_res["text"]

    # 4. Invariants preserved
    assert "Introductory paragraph with unstructured prose." in patched_text
    assert "Trailing prose remarks and ad-hoc author notes." in patched_text
    assert ':statement/grounding ["Vital Question, p. 75"]' in patched_text

    # 5. Space-D accepts the patched AST
    res_d_final = evaluate_document(patched_ast, {"posture": ":posture/deductive"})
    assert not is_anomaly(res_d_final)
    assert res_d_final["status"] == "valid"
