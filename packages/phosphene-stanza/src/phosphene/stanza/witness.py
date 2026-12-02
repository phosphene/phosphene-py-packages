"""The verbatim register: empirical verification of token-sequence selection.

Adheres to Topic 102248 / EschaBot Req 4 & T-438:
- We cannot invent or truncate token sequences.
- We CAN select token sequences while in verbatim read mode.
- Boundaries of the selection are arbitrary and that is fine.
- Other projections may be generated, but never marked verbatim.

A witness is valid iff, after token-preserving normalization, it is an
exact contiguous substring of the primary corpus at some integer offset.
This is a decidable predicate — no heuristic, no judgement call.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class NormalizationRule:
    """Ordered token-preserving transformation rule applied identically to corpus and witness."""

    rule_id: str
    description: str
    pattern: re.Pattern[str]
    replacement: str


DEFAULT_NORMALIZATION_RULES: tuple[NormalizationRule, ...] = (
    NormalizationRule(
        rule_id=":dash-canonicalization",
        description="Canonicalize dash glyphs: em/en dash -> hyphen",
        pattern=re.compile(r"[\u2013\u2014\u2015]"),
        replacement="-",
    ),
    NormalizationRule(
        rule_id=":superscript-digit-1",
        description="Canonicalize superscript footnote 1 -> plain 1",
        pattern=re.compile(r"\u00b9"),
        replacement="1",
    ),
    NormalizationRule(
        rule_id=":superscript-digit-2",
        description="Canonicalize superscript footnote 2 -> plain 2",
        pattern=re.compile(r"\u00b2"),
        replacement="2",
    ),
    NormalizationRule(
        rule_id=":superscript-digit-3",
        description="Canonicalize superscript footnote 3 -> plain 3",
        pattern=re.compile(r"\u00b3"),
        replacement="3",
    ),
    NormalizationRule(
        rule_id=":superscript-digit-4",
        description="Canonicalize superscript footnote 4 -> plain 4",
        pattern=re.compile(r"\u2074"),
        replacement="4",
    ),
    NormalizationRule(
        rule_id=":hyphen-whitespace-join",
        description="Join hyphenated line breaks keeping the hyphen: 'feed- back' -> 'feed-back'",
        pattern=re.compile(r"-\s+"),
        replacement="-",
    ),
    NormalizationRule(
        rule_id=":strip-whitespace-before-quote",
        description="Strip whitespace preceding single or double quote glyphs",
        pattern=re.compile(r" +(['\"])"),
        replacement=r"\1",
    ),
    NormalizationRule(
        rule_id=":strip-whitespace-after-quote",
        description="Strip whitespace following single or double quote glyphs",
        pattern=re.compile(r"(['\"])+ +"),
        replacement=r"\1",
    ),
    NormalizationRule(
        rule_id=":collapse-whitespace-runs",
        description="Collapse all runs of whitespace (spaces, tabs, newlines) to a single space",
        pattern=re.compile(r"\s+"),
        replacement=" ",
    ),
)


def sha256_digest(text: str) -> str:
    """Compute the lowercase hex SHA-256 digest of string text using UTF-8 encoding."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize(
    text: str | None,
    rules: tuple[NormalizationRule, ...] | list[NormalizationRule] | None = None,
) -> str:
    """Apply the published ordered normalization rules identically to corpus and witness."""
    if not text:
        return ""
    effective_rules = DEFAULT_NORMALIZATION_RULES if rules is None else rules
    acc = text
    for r in effective_rules:
        acc = r.pattern.sub(r.replacement, acc)
    return acc.strip()


def find_all_occurrences(haystack: str, needle: str) -> list[int]:
    """Returns a list of all 0-based integer start offsets of needle in haystack."""
    if not haystack or not needle:
        return []
    occurrences: list[int] = []
    start = 0
    while True:
        idx = haystack.find(needle, start)
        if idx == -1:
            break
        occurrences.append(idx)
        start = idx + 1
    return occurrences


@dataclass(frozen=True)
class WitnessLocation:
    """Deterministic code-located anchor calculation (T-438 / EschaBot Req 4)."""

    source_sha256: str
    region: str
    start: int | None
    end: int | None
    char_count: int
    occurrences: int
    is_unique: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "location/source-sha256": self.source_sha256,
            "location/region": self.region,
            "location/start": self.start,
            "location/end": self.end,
            "location/char-count": self.char_count,
            "location/occurrences": self.occurrences,
            "location/unique?": self.is_unique,
        }


def locate(
    corpus: str,
    witness: str,
    region: str = ":body",
    rules: tuple[NormalizationRule, ...] | list[NormalizationRule] | None = None,
) -> WitnessLocation:
    """Deterministic code-located anchor calculation."""
    c_sha = sha256_digest(corpus)
    norm_c = normalize(corpus, rules=rules)
    norm_w = normalize(witness, rules=rules)
    w_len = len(norm_w)
    occs = find_all_occurrences(norm_c, norm_w)
    cnt = len(occs)
    first_idx = occs[0] if cnt > 0 else None
    end_idx = (first_idx + w_len) if first_idx is not None else None

    return WitnessLocation(
        source_sha256=c_sha,
        region=region,
        start=first_idx,
        end=end_idx,
        char_count=w_len,
        occurrences=cnt,
        is_unique=(cnt == 1),
    )


def exact_contiguous(
    corpus: str,
    witness: str,
    rules: tuple[NormalizationRule, ...] | list[NormalizationRule] | None = None,
) -> bool:
    """True iff normalized witness is an exact contiguous substring of the normalized primary corpus.

    Boundaries are arbitrary by construction — any offset at which the witness occurs is acceptable.
    """
    loc = locate(corpus, witness, rules=rules)
    return loc.occurrences > 0


VerdictType = Literal[":verbatim", ":truncated", ":invented"]


@dataclass(frozen=True)
class WitnessVerdict:
    """Classifies a witness against the primary corpus."""

    text: str
    char_count: int
    zero_ellipses: bool
    exact_contiguous: bool
    offset: int | None
    occurrences: int
    is_unique: bool
    location: WitnessLocation
    verdict: VerdictType

    def as_dict(self) -> dict[str, Any]:
        return {
            "witness/text": self.text,
            "witness/char-count": self.char_count,
            "witness/zero-ellipses?": self.zero_ellipses,
            "witness/exact-contiguous?": self.exact_contiguous,
            "witness/offset": self.offset,
            "witness/occurrences": self.occurrences,
            "witness/unique?": self.is_unique,
            "witness/location": self.location.as_dict(),
            "witness/verdict": self.verdict,
        }


def verify_witness(
    corpus: str,
    witness: str,
    region: str = ":body",
    rules: tuple[NormalizationRule, ...] | list[NormalizationRule] | None = None,
) -> WitnessVerdict:
    """Classifies a witness against the primary corpus.

    Categorizes candidate witness as:
    - :verbatim  (zero-ellipses pass + exact-contiguous substring match)
    - :truncated (contains literal '...' or '…')
    - :invented  (absent, reordered, or fabricated words)
    """
    witness_str = witness or ""
    zero_ellipses = "..." not in witness_str and "\u2026" not in witness_str
    loc = locate(corpus, witness_str, region=region, rules=rules)
    is_exact = loc.occurrences > 0

    if is_exact:
        verdict: VerdictType = ":verbatim"
    elif zero_ellipses:
        verdict = ":invented"
    else:
        verdict = ":truncated"

    return WitnessVerdict(
        text=witness_str,
        char_count=len(witness_str),
        zero_ellipses=zero_ellipses,
        exact_contiguous=is_exact,
        offset=loc.start,
        occurrences=loc.occurrences,
        is_unique=loc.is_unique,
        location=loc,
        verdict=verdict,
    )


def verify_witnesses(
    corpus: str,
    witnesses: list[str],
    region: str = ":body",
    rules: tuple[NormalizationRule, ...] | list[NormalizationRule] | None = None,
) -> list[WitnessVerdict]:
    """Sequence of verification verdicts for a list of candidate witness strings."""
    return [
        verify_witness(corpus, w, region=region, rules=rules) for w in witnesses
    ]


def is_verbatim_register(verdicts: list[WitnessVerdict]) -> bool:
    """True iff every witness in the sequence has verdict :verbatim."""
    return bool(verdicts) and all(v.verdict == ":verbatim" for v in verdicts)


def is_boundary_arbitrary(
    corpus: str,
    witness_a: str,
    witness_b: str,
    rules: tuple[NormalizationRule, ...] | list[NormalizationRule] | None = None,
) -> bool:
    """Demonstrates edge arbitrariness: two witnesses that overlap or nest are

    both valid selections iff each is exact-contiguous. Returns true iff
    both pass the empirical gate — the boundary choice is not constrained.
    """
    return exact_contiguous(corpus, witness_a, rules=rules) and exact_contiguous(
        corpus, witness_b, rules=rules
    )
