"""Tests for Section-Level Nanopass Rewriting (Delta III) in phosphene.stanza."""

from __future__ import annotations

import re
import pytest

from phosphene.stanza.grammar import parse_document
from phosphene.stanza.lens import unform_document
from phosphene.stanza.refinement import (
    SectionSpec,
    apply_section_patch,
    find_section_zipper,
    patch_section_subtree,
    update_section_body,
)
from phosphene.stanza.witness import verify_witness

SAMPLE_DOC = """---
corpus: wisdom-1951
unit: GEN-000
status: draft
---

# Title of Document

Introductory preamble text.

## 1. Verbatim Textual Witness (zero ellipses)

> "The hypothesis seems to be due mainly to Ashby and Wiener..."

*Source: Wisdom (1951), pp. 5-6*

## 2. Natural Language Gloss

Wisdom refuses the singular founding myth and insists on dual genesis.

```clojure:logic/statement
{:statement/id :stmt.wisdom/dual-genesis
 :prose "Ashby and Wiener converged independently."}
```

## 3. Concluding Summary

End of dossier remarks.
"""

CORPUS_PRIMARY = """
If we consider life in terms of information alone, my contention was that we could predict none.
The hypothesis seems to be due mainly to Ashby and Wiener, though others had written on some of the resemblances.
Other writers contributed to the detail.
"""


def test_find_section_zipper_by_string_and_spec() -> None:
    """Verifies locating heading sections via string, regex, and explicit SectionSpec."""
    ast = parse_document(SAMPLE_DOC)

    # By plain substring
    z1 = find_section_zipper(ast, "1. Verbatim")
    assert z1 is not None
    assert z1.node.get("ast.node/heading") == "1. Verbatim Textual Witness (zero ellipses)"
    assert z1.node.get("ast.node/level") == 2

    # By regex in SectionSpec
    spec_re = SectionSpec(level=2, title=re.compile(r"^\d+\.\s+Natural\s+Language"))
    z2 = find_section_zipper(ast, spec_re)
    assert z2 is not None
    assert z2.node.get("ast.node/heading") == "2. Natural Language Gloss"

    # Non-existent section
    assert find_section_zipper(ast, "4. Non-Existent Section") is None


def test_update_section_body_preserves_logic_block() -> None:
    """Verifies update_section_body updates heading body while retaining attached logic blocks."""
    ast = parse_document(SAMPLE_DOC)
    sec_gloss = find_section_zipper(ast, "2. Natural Language")
    assert sec_gloss is not None

    updated_node = update_section_body(
        sec_gloss.node,
        "Updated gloss: Empirical convergence of neuro-homeostasis and cybernetics.",
    )

    assert "Updated gloss" in updated_node["stanza/prefix-raw"]
    assert "clojure:logic/statement" in updated_node["stanza/raw-snippet"]
    assert ":stmt.wisdom/dual-genesis" in updated_node["stanza/raw-snippet"]


def test_apply_section_patch_preserves_surroundings() -> None:
    """Verifies monotonic non-interference: only the targeted section changes; all else is byte-invariant."""
    new_verbatim_quote = (
        '> "The hypothesis seems to be due mainly to Ashby and Wiener, '
        'though others had written on some of the resemblances."\n\n'
        "*Source: Wisdom (1951), pp. 5-6 (Certified Verbatim)*"
    )

    res = apply_section_patch(
        SAMPLE_DOC,
        "1. Verbatim",
        lambda node: update_section_body(node, new_verbatim_quote),
    )

    patched_text = res["text"]

    # 1. Target section was updated
    assert new_verbatim_quote in patched_text

    # 2. YAML frontmatter is 100% byte-invariant
    assert patched_text.startswith("---\ncorpus: wisdom-1951\nunit: GEN-000\nstatus: draft\n---\n")

    # 3. Preceding heading and preamble are untouched
    assert "# Title of Document\n\nIntroductory preamble text." in patched_text

    # 4. Subsequent section and formal logic block are untouched
    assert "## 2. Natural Language Gloss" in patched_text
    assert "{:statement/id :stmt.wisdom/dual-genesis" in patched_text
    assert "## 3. Concluding Summary\n\nEnd of dossier remarks." in patched_text


def test_apply_section_patch_noop_on_miss() -> None:
    """Verifies OWA safety: unmatched section spec returns input string completely unmodified."""
    res = apply_section_patch(
        SAMPLE_DOC,
        "99. Non Existent",
        lambda node: update_section_body(node, "Should not be called"),
    )
    assert res["text"] == SAMPLE_DOC


def test_full_witness_to_section_nanopass_pipeline() -> None:
    """End-to-end integration: verifies witness from primary corpus and patches section monotonically."""
    candidate = "The hypothesis seems to be due mainly to Ashby and Wiener, though others had written on some of the resemblances."

    # 1. Empirical verification
    verdict = verify_witness(CORPUS_PRIMARY, candidate)
    assert verdict.verdict == ":verbatim"
    assert verdict.exact_contiguous is True

    # 2. Section Nanopass patch
    formatted_body = f"> \"{candidate}\"\n\n*Verified contiguous witness (offset {verdict.offset})*"
    res = apply_section_patch(
        SAMPLE_DOC,
        SectionSpec(level=2, title="1. Verbatim"),
        lambda node: update_section_body(node, formatted_body),
    )

    assert f"(offset {verdict.offset})" in res["text"]
    # Document cleanly re-parses with valid AST
    re_parsed = parse_document(res["text"])
    assert re_parsed["ast/type"] == ":ast/document"
    assert len(re_parsed["content"]) == len(parse_document(SAMPLE_DOC)["content"])
