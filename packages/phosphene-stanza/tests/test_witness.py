"""Tests for the empirical verbatim witness verification engine in phosphene.stanza."""

from __future__ import annotations

import pytest

from phosphene.stanza.witness import (
    exact_contiguous,
    is_boundary_arbitrary,
    is_verbatim_register,
    locate,
    normalize,
    verify_witness,
    verify_witnesses,
)

SAMPLE_CORPUS = """
If we consider life in terms of information alone, my contention was that we could predict none
of this inscrutable history. Why did life start so early? Why did it stagnate in morphological
structure for billions of years? Why were bacteria and archaea unaffected by environmental
and ecological upheavals on a global scale? Why is all complex life monophyletic, arising just
once in 4 billion years?
"""


def test_normalize_token_preserving_invariants() -> None:
    """Verifies that dash variants, superscripts, and whitespace normalize cleanly without semantic drift."""
    raw = "feed-\n  back loop—model¹ of bioenergetic  constraint."
    norm = normalize(raw)
    assert norm == "feed-back loop-model1 of bioenergetic constraint."


def test_locate_exact_and_unique() -> None:
    """Verifies offset calculation and uniqueness on exact contiguous substrings."""
    snippet = "Why did life start so early?"
    loc = locate(SAMPLE_CORPUS, snippet)
    assert loc.occurrences == 1
    assert loc.is_unique is True
    assert loc.start is not None
    assert loc.end is not None
    assert loc.char_count == len(snippet)

    # Re-slice from normalized corpus
    norm_c = normalize(SAMPLE_CORPUS)
    assert norm_c[loc.start : loc.end] == snippet


def test_verify_witness_verbatim() -> None:
    """Verifies valid selection achieves :verbatim verdict."""
    witness = "Why were bacteria and archaea unaffected by environmental and ecological upheavals"
    v = verify_witness(SAMPLE_CORPUS, witness)
    assert v.verdict == ":verbatim"
    assert v.zero_ellipses is True
    assert v.exact_contiguous is True
    assert v.occurrences == 1
    assert v.is_unique is True
    assert v.offset is not None

    d = v.as_dict()
    assert d["witness/verdict"] == ":verbatim"
    assert d["witness/exact-contiguous?"] is True


def test_verify_witness_truncated_rejection() -> None:
    """Verifies that elision markers ('...' or '…') trigger :truncated rejection even if words match."""
    # With ASCII ellipsis
    v1 = verify_witness(SAMPLE_CORPUS, "Why did life start so early? ... Why did it stagnate")
    assert v1.verdict == ":truncated"
    assert v1.zero_ellipses is False

    # With Unicode ellipsis
    v2 = verify_witness(SAMPLE_CORPUS, "Why did life start so early? … Why did it stagnate")
    assert v2.verdict == ":truncated"
    assert v2.zero_ellipses is False


def test_verify_witness_invented_rejection() -> None:
    """Verifies that fabricated or reordered words trigger :invented verdict."""
    # Injected word 'simple'
    v = verify_witness(
        SAMPLE_CORPUS, "Why did simple life start so early in morphological structure?"
    )
    assert v.verdict == ":invented"
    assert v.zero_ellipses is True
    assert v.exact_contiguous is False
    assert v.occurrences == 0
    assert v.offset is None


def test_verify_witnesses_batch_and_register() -> None:
    """Verifies sequence verification and verbatim register check."""
    valid_passages = [
        "Why did life start so early?",
        "Why is all complex life monophyletic, arising just once in 4 billion years?",
    ]
    verdicts = verify_witnesses(SAMPLE_CORPUS, valid_passages)
    assert len(verdicts) == 2
    assert is_verbatim_register(verdicts) is True

    # Mixed with an invented passage
    mixed = valid_passages + ["Why did eukaryotes evolve multiple times?"]
    mixed_verdicts = verify_witnesses(SAMPLE_CORPUS, mixed)
    assert is_verbatim_register(mixed_verdicts) is False
    assert mixed_verdicts[2].verdict == ":invented"


def test_boundary_arbitrariness_theorem() -> None:
    """Proves edge arbitrariness: nested or overlapping contiguous selections are both valid."""
    outer = "Why were bacteria and archaea unaffected by environmental and ecological upheavals on a global scale?"
    inner = "bacteria and archaea unaffected"
    assert is_boundary_arbitrary(SAMPLE_CORPUS, outer, inner) is True
