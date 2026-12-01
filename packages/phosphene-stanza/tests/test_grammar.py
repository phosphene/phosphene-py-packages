"""Tests for Tier 2: Hybrid Island Grammar (G_stream) in phosphene.stanza."""

from __future__ import annotations

import pathlib
from phosphene.stanza.grammar import parse_document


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


def test_parse_document_structure() -> None:
    ast = parse_document(SAMPLE_MARKDOWN)
    assert ast["ast/type"] == ":ast/document"
    assert ast["metadata"].get("uri") == "stanza/sample"
    assert len(ast["content"]) > 0
    assert ":stmt.test/sample-ceiling" in ast["coordinate-index"]

    node = ast["coordinate-index"][":stmt.test/sample-ceiling"]
    assert node["ast/type"] == ":ast/stanza"
    assert node["stanza/anchor"] == "stmt-001"
    assert node[":statement/id"] == ":stmt.test/sample-ceiling"


def test_registry_documents_parsing() -> None:
    root = pathlib.Path(__file__).parent.parent.parent.parent
    p1 = root / "registry" / "close-reads" / "lane-vital-question-ch01.md"
    p2 = root / "registry" / "style-guide" / "positive-predications.md"

    if p1.exists():
        ast1 = parse_document(p1.read_text(encoding="utf-8"))
        assert len(ast1["coordinate-index"]) > 0
        assert ":stmt.lane/info-vs-energy" in ast1["coordinate-index"]

    if p2.exists():
        ast2 = parse_document(p2.read_text(encoding="utf-8"))
        assert len(ast2["coordinate-index"]) > 0
        assert ":style.rule/chiasm" in ast2["coordinate-index"]
