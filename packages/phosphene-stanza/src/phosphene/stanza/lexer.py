"""Tier 1: Stateless Boundary Lexer (L_lex) for phosphene.stanza in Python.

Adheres to :research.epistemic-architecture/problem-space-v3:
- Pure, stateless single-pass line tokenizer emitting tagged token tuples/records.
- Losslessness Invariant: Reconstructing token slices reproduces original text exactly.
- Statelessness Invariant: Zero internal mode flags or lookback state.
- Prefix Disjointness: Delimiters and formal island heads are distinct from open prose.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal

TokenTag = Literal[
    ":tok/hr",
    ":tok/fence",
    ":tok/anchor",
    ":tok/heading",
    ":tok/bullet",
    ":tok/bullet-kv",
    ":tok/quote",
    ":tok/kv",
    ":tok/blank",
    ":tok/prose",
]

_FENCE_RE = re.compile(r"^```([a-zA-Z0-9_\-\./:]*)(\s+.*)?$")
_HR_RE = re.compile(r"^---$")
_ANCHOR_RE = re.compile(r"^<a\s+id=[\"']([^\"']+)[\"']>\s*</a>$")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
_QUOTE_RE = re.compile(r"^>\s?(.*)$")
_KV_RE = re.compile(r"^([a-zA-Z0-9_\-\./]+):\s*(.*)$")
_BOLD_KV_RE = re.compile(r"^\*\*([^*]+):\*\*\s*(.*)$")
_BLANK_RE = re.compile(r"^\s*$")


def _clean_val(v: str | None) -> str:
    s = (v or "").strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1].strip()
    return s


def _parse_kw(k: str) -> str:
    trimmed = k.strip()
    if not trimmed.startswith(":"):
        return f":{trimmed}"
    return trimmed


@dataclass(frozen=True)
class Token:
    """Immutable representation of a boundary sign."""

    tag: TokenTag
    payload: Any
    raw: str
    line: int


def lex_line(line: str) -> tuple[TokenTag, Any]:
    """Pure stateless line tokenizer.

    Returns (tag, payload).
    """
    if _HR_RE.match(line):
        return ":tok/hr", None

    if _BLANK_RE.match(line):
        return ":tok/blank", None

    m = _FENCE_RE.match(line)
    if m:
        info = m.group(1) or None
        params = (m.group(2) or "").strip() or None
        return ":tok/fence", {"info": info, "params": params}

    m = _ANCHOR_RE.match(line)
    if m:
        return ":tok/anchor", m.group(1)

    m = _HEADING_RE.match(line)
    if m:
        return ":tok/heading", {"level": len(m.group(1)), "text": m.group(2)}

    m = _QUOTE_RE.match(line)
    if m:
        return ":tok/quote", m.group(1)

    m = _BULLET_RE.match(line)
    if m:
        indent = len(m.group(1))
        content = m.group(2)
        m_bold = _BOLD_KV_RE.match(content)
        if m_bold:
            return ":tok/bullet-kv", {
                "indent": indent,
                "key": _parse_kw(m_bold.group(1)),
                "value": _clean_val(m_bold.group(2)),
            }
        m_kv = _KV_RE.match(content)
        if m_kv:
            return ":tok/bullet-kv", {
                "indent": indent,
                "key": _parse_kw(m_kv.group(1)),
                "value": _clean_val(m_kv.group(2)),
            }
        return ":tok/bullet", {"indent": indent, "text": _clean_val(content)}

    m = _KV_RE.match(line)
    if m:
        return ":tok/kv", {
            "key": _parse_kw(m.group(1)),
            "value": _clean_val(m.group(2)),
        }

    return ":tok/prose", line


def lex_document(raw_text: str) -> list[Token]:
    """Pure function: transforms raw markdown string into a list of tagged tokens.

    Preserves exact newline terminators to guarantee strict losslessness.
    """
    if not raw_text:
        return []

    lines = raw_text.split("\n")
    tokens: list[Token] = []
    total_lines = len(lines)

    for idx, line in enumerate(lines):
        has_newline = idx < (total_lines - 1)
        raw_slice = f"{line}\n" if has_newline else line
        tag, payload = lex_line(line)
        tokens.append(
            Token(
                tag=tag,
                payload=payload,
                raw=raw_slice,
                line=idx + 1,
            )
        )

    return tokens


def reconstruct_text(tokens: list[Token]) -> str:
    """Pure function: losslessly reconstructs original text from tokens."""
    return "".join(t.raw for t in tokens)
