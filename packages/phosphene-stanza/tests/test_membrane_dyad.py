"""Tests for Epistemic Membrane Policy & Dyadic Relational Projections in Python (T-STZ-08)."""

from __future__ import annotations

from phosphene.stanza.grammar import parse_document
from phosphene.stanza.membrane import (
    evaluate_document,
    is_anomaly,
    project_deductive,
    project_dyads,
    project_open,
)

VALID_DYAD_MARKDOWN = """---
uri: stanza/dyad-sample
title: Dyad Sample Document
status: provisional
---

# Section Zero

Introductory prose text.

<a id="stmt-001"></a>
### STMT-001: Generalization (`:stmt.cybernetics/ashby-homeostat`)
* **Coordinate:** `:stmt.cybernetics/ashby-homeostat`
* **Kind:** `:epistemic/generalization`

```clojure:logic/statement
{:statement/id :stmt.cybernetics/ashby-homeostat
 :statement/kind :epistemic/generalization
 :statement/prose "Ashby's Homeostat operates deterministically; its state space is bounded by mechanical uniselectors."
 :statement/antecedents [:obs.cybernetics/uniselector]
 :statement/grounding ["Ashby (1952), p. 100"]}
```

<a id="bound-001"></a>
### BOUND-001: Scope Demarcation (`:bound.cybernetics/ashby-no-neurophys`)
* **Coordinate:** `:bound.cybernetics/ashby-no-neurophys`
* **Target:** `:stmt.cybernetics/ashby-homeostat`
* **Kind:** `:boundary/ontological-exclusion`

```clojure:logic/boundary
{:boundary/id :bound.cybernetics/ashby-no-neurophys
 :boundary/target :stmt.cybernetics/ashby-homeostat
 :boundary/kind :boundary/ontological-exclusion
 :boundary/negation "No structural identity with central nervous system tissue or synaptic plasticity."
 :boundary/mode :boundary.mode/existence-proof-only}
```

Trailing prose commentary.
"""

ORPHAN_BOUNDARY_MARKDOWN = """---
uri: stanza/orphan-sample
title: Orphan Boundary Document
status: provisional
---

<a id="bound-001"></a>
### BOUND-001: Scope Demarcation (`:bound.cybernetics/orphan`)
* **Coordinate:** `:bound.cybernetics/orphan`
* **Target:** `:stmt.missing/does-not-exist`
* **Kind:** `:boundary/ontological-exclusion`

```clojure:logic/boundary
{:boundary/id :bound.cybernetics/orphan
 :boundary/target :stmt.missing/does-not-exist
 :boundary/kind :boundary/ontological-exclusion
 :boundary/negation "Orphaned boundary exclusion."
 :boundary/mode :boundary.mode/existence-proof-only}
```
"""


def test_space_o_permissive_evaluation() -> None:
    ast = parse_document(ORPHAN_BOUNDARY_MARKDOWN)
    res = evaluate_document(ast, {"posture": ":posture/open"})
    assert not is_anomaly(res)
    assert res["status"] == "valid"


def test_space_d_referential_integrity_rejection() -> None:
    ast = parse_document(ORPHAN_BOUNDARY_MARKDOWN)
    res = evaluate_document(ast, {"posture": ":posture/deductive"})
    assert is_anomaly(res)
    assert "non-existent coordinate" in res["anomaly/message"]


def test_space_d_valid_dyad_projection() -> None:
    ast = parse_document(VALID_DYAD_MARKDOWN)
    deductive_doc = project_deductive(ast)
    assert not is_anomaly(deductive_doc)

    content = deductive_doc["content"]
    assert len(content) == 2
    types = [n["stanza/type"] for n in content]
    assert ":statement" in types
    assert ":boundary" in types


def test_project_dyads_morphic_lens() -> None:
    ast = parse_document(VALID_DYAD_MARKDOWN)
    dyad_res = project_dyads(ast)
    assert "dyads" in dyad_res

    dyads = dyad_res["dyads"]
    assert len(dyads) == 1

    first_dyad = dyads[0]
    stmt = first_dyad["dyad/statement"]
    bounds = first_dyad["dyad/boundaries"]

    assert stmt["coordinate"] == ":stmt.cybernetics/ashby-homeostat"
    assert len(bounds) == 1
    assert bounds[0]["coordinate"] == ":bound.cybernetics/ashby-no-neurophys"


def test_project_dyads_unpaired_boundaries() -> None:
    ast = parse_document(ORPHAN_BOUNDARY_MARKDOWN)
    dyad_res = project_dyads(ast)
    assert "dyad/unpaired-boundaries" in dyad_res
    assert len(dyad_res["dyad/unpaired-boundaries"]) == 1
    assert dyad_res["dyad/unpaired-boundaries"][0]["coordinate"] == ":bound.cybernetics/orphan"
