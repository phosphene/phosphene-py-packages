"""Close-Read Data Models and Hot Indexing Engine for mdrag.

Provides formal InvariantStatic models for verbatim close reads, natural language
glosses, logic blocks, and S-expressions.
Implements the hot-lookup index (CoordinateIndex) enabling O(1) key lookups,
byte-offset seeking, and key-set queries across Markdown documents.
"""

from __future__ import annotations

import re
from typing import Annotated

from pydantic import Field, StringConstraints

from phosphene.mdrag.core import InvariantStatic
from phosphene.mdrag.models import MarkdownAST
from phosphene.mdrag.statements import HickeyCoordinate

CloseReadCoordinate = Annotated[
    str,
    StringConstraints(pattern=r"^:cr\.[a-z0-9_.-]+(/[a-z0-9_.-]+)?$"),
    Field(
        description=(
            "Hickey close-read coordinate keyword (e.g. :cr.lane/info-vs-energy)"
        )
    ),
]


class CloseReadVerbatimPayload(InvariantStatic):
    """Payload schema for :close-read/verbatim blocks.

    Enforces zero-ellipsis invariant: absolute zero '...' or '…' elisions.
    Verbatim text must be an exact, continuous, unabridged substring.
    """

    id: CloseReadCoordinate
    author: str = Field(..., description="Author of the verbatim passage")
    work: str = Field(..., description="Title of the source work")
    year: int = Field(..., description="Year of publication")
    page_coordinates: str = Field(..., description="Page, chapter, or section locator")
    verbatim_text: str = Field(
        ..., description="Exact, unabridged text (zero ellipses permitted)"
    )

    def model_post_init(self, context: object) -> None:
        """Validate the zero-ellipsis invariant."""
        super().model_post_init(context)
        if "..." in self.verbatim_text or "…" in self.verbatim_text:
            msg = (
                f"Zero-ellipsis invariant violated in {self.id}: "
                "ellipses are strictly prohibited."
            )
            raise ValueError(msg)


class CloseReadGlossPayload(InvariantStatic):
    """Payload schema for :close-read/gloss blocks.

    Captures natural language interpretation, rehearsing the author's gears
    in their native terms without deficit storytelling.
    """

    id: CloseReadCoordinate
    verbatim_ref: CloseReadCoordinate = Field(
        ..., description="Reference to the verbatim block coordinate"
    )
    gloss_text: str = Field(..., description="Expository natural language gloss")


class CloseReadEntryPayload(InvariantStatic):
    """Unified composite payload schema for :close-read/entry blocks.

    Bundles verbatim passage, natural language gloss, logic, and S-expression.
    """

    id: CloseReadCoordinate
    verbatim: CloseReadVerbatimPayload
    gloss: CloseReadGlossPayload
    logic_id: HickeyCoordinate
    sexp_id: HickeyCoordinate


class BlockIndexEntry(InvariantStatic):
    """An entry in the hot lookup index pointing directly into markdown text."""

    coordinate: str = Field(
        ..., description="Hickey namespaced coordinate (:stmt.bio/..., :cr.lane/...)"
    )
    block_type: str = Field(
        ..., description="AST block type (e.g. 'close-read/verbatim')"
    )
    seq_index: int = Field(..., description="0-based sequence index in document AST")
    byte_offset_start: int = Field(
        ..., ge=0, description="Byte start offset in raw markdown text"
    )
    byte_offset_end: int = Field(
        ..., ge=0, description="Byte end offset in raw markdown text"
    )
    line_start: int = Field(..., ge=1, description="1-based starting line number")
    line_end: int = Field(..., ge=1, description="1-based ending line number")


class CoordinateIndex(InvariantStatic):
    """Hot lookup index for seeking and addressing data via Hickey coordinates.

    Maintains O(1) coordinate -> BlockIndexEntry mappings, enabling:
    - Hot coordinate lookups
    - Key-set filtering (e.g. find all :cr.lane/* blocks)
    - POSIX-level byte-seeking into raw markdown files.
    """

    uri: str = Field(..., description="Document URI")
    entries: dict[str, BlockIndexEntry] = Field(
        default_factory=dict,
        description="Map of coordinate -> BlockIndexEntry",
    )

    @classmethod
    def build(cls, doc_text: str, ast: MarkdownAST) -> CoordinateIndex:
        """Pure function: builds a hot CoordinateIndex from raw text and MarkdownAST."""
        entries: dict[str, BlockIndexEntry] = {}

        coord_pattern = re.compile(
            r"""(?:[:a-zA-Z0-9_-]+/(?:id|coord)\s+([:][a-z0-9_.-]+(?:/[a-z0-9_.-]+)?)|"""
            r"""id=["']([:][a-z0-9_.-]+(?:/[a-z0-9_.-]+)?)["']|"""
            r"""\(\s*\*{2}Statement\s*\(([:][a-z0-9_.-]+(?:/[a-z0-9_.-]+)?)\)\*{2}\)|"""
            r"""id:\s*([:][a-z0-9_.-]+(?:/[a-z0-9_.-]+)?))"""
        )

        # Search coordinates in blocks
        for seq_idx, block in enumerate(ast.blocks):
            block_id = block.attrs.get("id") or block.attrs.get("coordinate")
            if block_id and isinstance(block_id, str) and block_id.startswith(":"):
                m = re.search(re.escape(block_id), doc_text)
                if m:
                    start_b = len(doc_text[: m.start()].encode("utf-8"))
                    end_b = len(doc_text[: m.end()].encode("utf-8"))
                    line_no = doc_text[: m.start()].count("\n") + 1
                    entries[block_id] = BlockIndexEntry(
                        coordinate=block_id,
                        block_type=block.type,
                        seq_index=seq_idx,
                        byte_offset_start=start_b,
                        byte_offset_end=end_b,
                        line_start=line_no,
                        line_end=line_no + doc_text[m.start() : m.end()].count("\n"),
                    )

        # In addition, scan all fenced blocks or comments for embedded coordinates
        for m in coord_pattern.finditer(doc_text):
            # Find the exact group index that matched
            matched_group = next(
                (i + 1, g) for i, g in enumerate(m.groups()) if g is not None
            )
            group_idx, coord = matched_group
            if coord not in entries:
                coord_start = m.start(group_idx)
                coord_end = m.end(group_idx)
                start_b = len(doc_text[:coord_start].encode("utf-8"))
                end_b = len(doc_text[:coord_end].encode("utf-8"))
                line_no = doc_text[:coord_start].count("\n") + 1
                entries[coord] = BlockIndexEntry(
                    coordinate=coord,
                    block_type="fenced/embedded",
                    seq_index=len(entries),
                    byte_offset_start=start_b,
                    byte_offset_end=end_b,
                    line_start=line_no,
                    line_end=line_no + doc_text[coord_start:coord_end].count("\n"),
                )

        return cls(uri=ast.uri, entries=entries)

    def lookup(self, coordinate: str) -> BlockIndexEntry | None:
        """O(1) lookup of a block entry by coordinate."""
        return self.entries.get(coordinate)

    def filter_keyset(self, prefix: str) -> list[BlockIndexEntry]:
        """Returns all entries matching a coordinate prefix (e.g. ':cr.lane/')."""
        return [
            entry for coord, entry in self.entries.items() if coord.startswith(prefix)
        ]

    def seek_content(self, doc_bytes: bytes, coordinate: str) -> bytes | None:
        """Direct byte-seeking into raw document bytes using the hot index."""
        entry = self.lookup(coordinate)
        if not entry:
            return None
        return doc_bytes[entry.byte_offset_start : entry.byte_offset_end]
