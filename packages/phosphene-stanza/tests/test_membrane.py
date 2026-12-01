"""Tests for Tier 4: Tunable Epistemic Membrane Policy Lenses in Python."""

from __future__ import annotations

from phosphene.stanza.grammar import parse_document
from phosphene.stanza.membrane import (
    evaluate_document,
    is_anomaly,
    project_deductive,
    project_open,
)

VALID_MARKDOWN = """---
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
 :statement/antecedents [:obs.bio/antecedent]
 :statement/grounding ["Primary source p. 42"]
 :statement/consequent :barrier/consequent}
```

Trailing prose remarks and ad-hoc author notes."""

INVALID_ANTECEDENT_MARKDOWN = """---
uri: stanza/sample-invalid
title: Invalid Antecedent Document
---

### STMT-002: Ungrounded Antecedent (`:stmt.test/ungrounded`)

```clojure:logic/statement
{:statement/id :stmt.test/ungrounded
 :statement/kind :epistemic/generalization
 :statement/prose "Ungrounded assertion."
 :statement/antecedents [:obs.bio/antecedent]}
```"""

PROSE_ONLY_MARKDOWN = """---
uri: stanza/prose-only
title: Pure Prose Document
---

Just unstructured prose without any formal stanzas."""


def test_membrane_posture_open() -> None:
    ast = parse_document(VALID_MARKDOWN)
    res = evaluate_document(ast, {"posture": ":posture/open"})
    assert not is_anomaly(res)
    assert res["status"] == "valid"
    assert res["posture"] == ":posture/open"

    ast_invalid = parse_document(INVALID_ANTECEDENT_MARKDOWN)
    res_invalid = evaluate_document(ast_invalid, {"posture": ":posture/open"})
    assert not is_anomaly(res_invalid)
    assert res_invalid["status"] == "valid"


def test_membrane_posture_deductive() -> None:
    ast = parse_document(VALID_MARKDOWN)
    res = evaluate_document(ast, {"posture": ":posture/deductive"})
    assert not is_anomaly(res)
    assert res["status"] == "valid"
    assert res["posture"] == ":posture/deductive"

    # Utterances stripped by default
    content = res["document"]["content"]
    assert all(n.get("ast/type") == ":ast/stanza" for n in content)

    # Missing grounding failure
    ast_invalid = parse_document(INVALID_ANTECEDENT_MARKDOWN)
    res_invalid = evaluate_document(ast_invalid, {"posture": ":posture/deductive"})
    assert is_anomaly(res_invalid)
    assert res_invalid["cognitect.anomalies/category"] == ":cognitect.anomalies/incorrect"
    assert "grounding" in res_invalid["anomaly/message"]

    # Prose only failure
    ast_prose = parse_document(PROSE_ONLY_MARKDOWN)
    res_prose = evaluate_document(ast_prose, {"posture": ":posture/deductive"})
    assert is_anomaly(res_prose)
    assert res_prose["cognitect.anomalies/category"] == ":cognitect.anomalies/incorrect"
    assert "zero formal stanzas" in res_prose["anomaly/message"]


def test_membrane_projection_lenses() -> None:
    ast = parse_document(VALID_MARKDOWN)

    proj_o = project_open(ast)
    assert not is_anomaly(proj_o)
    assert any(n.get("ast/type") == ":ast/utterance" for n in proj_o["content"])

    proj_d = project_deductive(ast)
    assert not is_anomaly(proj_d)
    assert all(n.get("ast/type") == ":ast/stanza" for n in proj_d["content"])
