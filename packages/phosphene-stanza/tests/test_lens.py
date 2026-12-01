"""Tests for Tier 3: Bidirectional Conformance & Lossless Round-Trip Lens in Python."""

from __future__ import annotations

import pathlib
from phosphene.stanza.grammar import parse_document
from phosphene.stanza.lens import unform_document
from phosphene.stanza.zipper import update_ast_subtree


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
 :statement/antecedents [:obs.bio/antecedent]
 :statement/consequent :barrier/consequent}
```

Trailing prose remarks and ad-hoc author notes."""


def test_round_trip_preservation() -> None:
    ast = parse_document(SAMPLE_MARKDOWN)
    unformed = unform_document(ast)
    assert unformed == SAMPLE_MARKDOWN


def test_registry_documents_round_trip() -> None:
    root = pathlib.Path(__file__).parent.parent.parent.parent
    p1 = root / "registry" / "close-reads" / "lane-vital-question-ch01.md"
    p2 = root / "registry" / "style-guide" / "positive-predications.md"

    if p1.exists():
        text1 = p1.read_text(encoding="utf-8")
        assert unform_document(parse_document(text1)) == text1

    if p2.exists():
        text2 = p2.read_text(encoding="utf-8")
        assert unform_document(parse_document(text2)) == text2


def test_monotonic_mutation_round_trip() -> None:
    ast = parse_document(SAMPLE_MARKDOWN)
    target_coord = ":stmt.test/sample-ceiling"

    def updater(node: dict) -> dict:
        new_node = dict(node)
        new_node["logic/edn-raw"] = """{:statement/id :stmt.test/sample-ceiling
 :statement/kind :epistemic/generalization
 :statement/prose "Test assertion."
 :statement/antecedents [:obs.bio/antecedent]
 :statement/consequent :barrier/consequent
 :statement/status :hardened}
"""
        return new_node

    updated_ast = update_ast_subtree(ast, target_coord, updater)
    updated_text = unform_document(updated_ast)

    assert updated_text != SAMPLE_MARKDOWN
    assert ":statement/status :hardened" in updated_text
    assert "Introductory paragraph with unstructured prose." in updated_text
    assert "Trailing prose remarks and ad-hoc author notes." in updated_text
    assert '<a id="stmt-001"></a>' in updated_text
