"""Tests for Boundary Island Grammar and Dyadic Indexing in Python (T-STZ-07)."""

from __future__ import annotations

from phosphene.stanza.grammar import parse_document
from phosphene.stanza.lens import unform_document

SAMPLE_DYAD_MARKDOWN = """---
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
 :statement/antecedents [:obs.cybernetics/uniselector]}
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


def test_boundary_island_parsing_and_dyad_index() -> None:
    ast = parse_document(SAMPLE_DYAD_MARKDOWN)
    assert ast["ast/type"] == ":ast/document"

    coord_index = ast["coordinate-index"]
    assert ":stmt.cybernetics/ashby-homeostat" in coord_index
    assert ":bound.cybernetics/ashby-no-neurophys" in coord_index

    stmt_node = coord_index[":stmt.cybernetics/ashby-homeostat"]
    bound_node = coord_index[":bound.cybernetics/ashby-no-neurophys"]

    assert stmt_node["stanza/type"] == ":statement"
    assert bound_node["stanza/type"] == ":boundary"
    assert bound_node.get(":boundary/target") == ":stmt.cybernetics/ashby-homeostat"

    # Verify boundary index dyadic resolution
    boundary_index = ast["boundary-index"]
    assert ":stmt.cybernetics/ashby-homeostat" in boundary_index
    bounds = boundary_index[":stmt.cybernetics/ashby-homeostat"]
    assert len(bounds) == 1
    assert bounds[0]["coordinate"] == ":bound.cybernetics/ashby-no-neurophys"


def test_lossless_round_trip_with_boundary_islands() -> None:
    ast = parse_document(SAMPLE_DYAD_MARKDOWN)
    reconstructed = unform_document(ast)
    assert reconstructed == SAMPLE_DYAD_MARKDOWN


def test_monotonic_boundary_mutation() -> None:
    ast = parse_document(SAMPLE_DYAD_MARKDOWN)
    bound_node = ast["coordinate-index"][":bound.cybernetics/ashby-no-neurophys"]
    bound_node["logic/edn-raw"] = """{:boundary/id :bound.cybernetics/ashby-no-neurophys
 :boundary/target :stmt.cybernetics/ashby-homeostat
 :boundary/kind :boundary/ontological-exclusion
 :boundary/negation "Sharpened negation text."
 :boundary/mode :boundary.mode/existence-proof-only}"""

    unformed = unform_document(ast)
    assert "Sharpened negation text." in unformed
    assert "Ashby's Homeostat operates deterministically" in unformed
    assert "Introductory prose text." in unformed
    assert "Trailing prose commentary." in unformed
