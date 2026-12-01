"""Tests for Tier 1: Stateless Boundary Lexer (L_lex) in phosphene.stanza."""

from __future__ import annotations

import pathlib
from phosphene.stanza.lexer import lex_document, reconstruct_text


SAMPLE_MARKDOWN = """---
uri: stanza/test
status: draft
---

# Title of Document

<a id="stmt-001"></a>
### :stmt.bio/atp-ceiling
* **Coordinate:** `:stmt.bio/atp-ceiling`
* **Author:** Nick Lane
- Simple bullet point

> Certified verbatim passage without ellipses.

```clojure:logic/statement
{:statement/id :stmt.bio/atp-ceiling
 :statement/kind :epistemic/generalization}
```

Unstructured prose paragraph discussing bioenergetic limits.
Follow-up prose sentence."""


def test_lossless_reconstruction() -> None:
    tokens = lex_document(SAMPLE_MARKDOWN)
    reconstructed = reconstruct_text(tokens)
    assert reconstructed == SAMPLE_MARKDOWN
    assert len(tokens) > 0


def test_token_tags_and_prefix_disjointness() -> None:
    tokens = lex_document(SAMPLE_MARKDOWN)
    tags = [t.tag for t in tokens]
    assert ":tok/hr" in tags
    assert ":tok/heading" in tags
    assert ":tok/anchor" in tags
    assert ":tok/bullet-kv" in tags
    assert ":tok/bullet" in tags
    assert ":tok/quote" in tags
    assert ":tok/fence" in tags
    assert ":tok/prose" in tags


def test_empty_and_edge_cases() -> None:
    assert lex_document("") == []
    assert reconstruct_text(lex_document("single line")) == "single line"
    assert reconstruct_text(lex_document("line 1\nline 2")) == "line 1\nline 2"


def test_actual_registry_documents() -> None:
    root = pathlib.Path(__file__).parent.parent.parent.parent
    p1 = root / "registry" / "close-reads" / "lane-vital-question-ch01.md"
    p2 = root / "registry" / "style-guide" / "positive-predications.md"

    if p1.exists():
        text1 = p1.read_text(encoding="utf-8")
        assert reconstruct_text(lex_document(text1)) == text1

    if p2.exists():
        text2 = p2.read_text(encoding="utf-8")
        assert reconstruct_text(lex_document(text2)) == text2
