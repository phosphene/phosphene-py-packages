"""Tier 2: Hybrid Island Grammar (G_stream) for phosphene.stanza in Python.

Adheres to :research.epistemic-architecture/problem-space-v3:
- Partitions token streams into closed formal islands and open lossless prose utterances.
- Conforms surface Markdown streams into open-world entity ASTs conforming to bare (s/keys).
- Preserves exact raw token slices and provenance for bidirectional unforming (T-STZ-03).
- Indexes sovereign coordinates and relational boundary dyads (T-STZ-07).
"""

from __future__ import annotations

import re
from typing import Any
from phosphene.stanza.lexer import Token, lex_document


def _parse_coord_kw(v: Any) -> str | None:
    if not v:
        return None
    s = str(v).strip().strip("`\"'")
    if s.startswith(":"):
        return s
    return f":{s}"


def _parse_frontmatter(tokens: list[Token]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for tok in tokens:
        if tok.tag == ":tok/kv" or tok.tag == ":tok/bullet-kv":
            k = tok.payload["key"]
            v = tok.payload["value"]
            clean_k = k[1:] if k.startswith(":") else k
            metadata[clean_k] = v
        elif tok.tag == ":tok/bullet":
            metadata.setdefault("tags", []).append(tok.payload["text"])
    return metadata


def parse_document(raw_text: str) -> dict[str, Any]:
    """Pure end-to-end parser: raw markdown string -> tokens -> open-world AST."""
    tokens = lex_document(raw_text)
    if not tokens:
        return {
            "ast/type": ":ast/document",
            "metadata": {},
            "content": [],
            "coordinate-index": {},
            "boundary-index": {},
            "frontmatter/raw": "",
            "frontmatter/original-metadata": {},
        }

    idx = 0
    total = len(tokens)
    metadata: dict[str, Any] = {}
    fm_raw: str = ""

    # Check for frontmatter island
    if total >= 3 and tokens[0].tag == ":tok/hr":
        fm_tokens: list[Token] = [tokens[0]]
        close_idx = -1
        for i in range(1, total):
            fm_tokens.append(tokens[i])
            if tokens[i].tag == ":tok/hr":
                close_idx = i
                break
        if close_idx != -1:
            metadata = _parse_frontmatter(fm_tokens[1:-1])
            fm_raw = "".join(t.raw for t in fm_tokens)
            idx = close_idx + 1

    content: list[dict[str, Any]] = []

    while idx < total:
        tok = tokens[idx]

        # Stanza island: anchor or heading followed by metadata/logic
        if tok.tag in (":tok/anchor", ":tok/heading"):
            anchor_id: str | None = None
            anchor_tok: Token | None = None
            if tok.tag == ":tok/anchor":
                anchor_id = tok.payload
                anchor_tok = tok
                idx += 1
                if idx < total and tokens[idx].tag == ":tok/heading":
                    heading_tok = tokens[idx]
                    idx += 1
                else:
                    heading_tok = None
            else:
                heading_tok = tok
                idx += 1

            stanza_meta: dict[str, Any] = {}
            quotes: list[str] = []
            prose_lines: list[str] = []
            logic_edn_lines: list[str] = []
            fence_info: str | None = None
            in_logic = False
            stanza_tokens: list[Token] = []
            if anchor_tok:
                stanza_tokens.append(anchor_tok)
            if heading_tok:
                stanza_tokens.append(heading_tok)
            prefix_tokens: list[Token] = list(stanza_tokens)

            while idx < total:
                cur = tokens[idx]
                if cur.tag == ":tok/anchor" or (cur.tag == ":tok/heading" and not in_logic):
                    break
                if cur.tag == ":tok/hr" and not in_logic:
                    break

                if cur.tag == ":tok/fence":
                    info = (cur.payload.get("info") or "") if cur.payload else ""
                    if info.startswith("clojure:logic/"):
                        in_logic = True
                        fence_info = info
                        stanza_tokens.append(cur)
                        idx += 1
                        continue
                    elif in_logic:
                        in_logic = False
                        stanza_tokens.append(cur)
                        idx += 1
                        continue

                stanza_tokens.append(cur)
                if in_logic:
                    logic_edn_lines.append(cur.raw)
                else:
                    prefix_tokens.append(cur)
                    if cur.tag == ":tok/bullet-kv":
                        k = cur.payload["key"]
                        v = cur.payload["value"]
                        stanza_meta[k] = v
                    elif cur.tag == ":tok/quote":
                        quotes.append(cur.payload)
                    elif cur.tag == ":tok/prose":
                        prose_lines.append(cur.payload)

                idx += 1

            heading_text = heading_tok.payload["text"] if heading_tok else ""
            heading_level = heading_tok.payload["level"] if heading_tok else 3

            edn_raw = "".join(logic_edn_lines) if logic_edn_lines else ""

            # Check logic fence info or EDN content for stanza typing
            has_boundary_fence = fence_info == "clojure:logic/boundary" or ":boundary/id" in edn_raw
            has_stmt_fence = fence_info == "clojure:logic/statement" or ":statement/id" in edn_raw
            has_chiasm_fence = fence_info == "clojure:logic/chiasm" or ":chiasm/id" in edn_raw
            has_model_fence = fence_info == "clojure:logic/model-standup" or ":model/id" in edn_raw

            raw_target = (
                stanza_meta.get(":Target")
                or stanza_meta.get(":target")
                or (re.search(r":boundary/target\s+(:[a-z0-9_.-]+(/[a-z0-9_.-]+)?)", edn_raw).group(1) if re.search(r":boundary/target\s+(:[a-z0-9_.-]+(/[a-z0-9_.-]+)?)", edn_raw) else None)
            )
            target_coord = _parse_coord_kw(raw_target)

            stanza_type = ":section"
            if has_boundary_fence or (target_coord and (stanza_meta.get(":Kind") or stanza_meta.get(":kind"))):
                stanza_type = ":boundary"
            elif has_stmt_fence or stanza_meta.get(":Kind") or stanza_meta.get(":kind"):
                stanza_type = ":statement"
            elif has_chiasm_fence:
                stanza_type = ":chiasm"
            elif has_model_fence:
                stanza_type = ":model-standup"

            coord_raw = (
                stanza_meta.get(":Coordinate")
                or stanza_meta.get(":coordinate")
                or (re.search(r":(statement|boundary|chiasm|model)/id\s+(:[a-z0-9_.-]+(/[a-z0-9_.-]+)?)", edn_raw).group(2) if re.search(r":(statement|boundary|chiasm|model)/id\s+(:[a-z0-9_.-]+(/[a-z0-9_.-]+)?)", edn_raw) else None)
                or (re.search(r":[a-z0-9_.-]+(/[a-z0-9_.-]+)?", heading_text).group(0) if re.search(r":[a-z0-9_.-]+(/[a-z0-9_.-]+)?", heading_text) else None)
            )
            coord = _parse_coord_kw(coord_raw)

            raw_snippet = "".join(t.raw for t in stanza_tokens)
            prefix_raw = "".join(t.raw for t in prefix_tokens)

            node: dict[str, Any] = {
                "ast/type": ":ast/stanza",
                "stanza/type": stanza_type,
                "ast.node/heading": heading_text,
                "ast.node/level": heading_level,
                "stanza/raw-snippet": raw_snippet,
                "stanza/prefix-raw": prefix_raw,
                "stanza/fence-info": fence_info,
            }
            if anchor_id:
                node["stanza/anchor"] = anchor_id
            if coord:
                node["coordinate"] = coord
                if stanza_type == ":statement":
                    node[":statement/id"] = coord
                elif stanza_type == ":boundary":
                    node[":boundary/id"] = coord
                elif stanza_type == ":chiasm":
                    node[":chiasm/id"] = coord
                elif stanza_type == ":model-standup":
                    node[":model/id"] = coord
            if target_coord:
                node[":boundary/target"] = target_coord
                node["boundary/target"] = target_coord
            if stanza_meta:
                node["stanza/metadata"] = stanza_meta
            if quotes:
                node["quotes"] = quotes
            if prose_lines:
                node["prose-lines"] = prose_lines
            if edn_raw:
                node["logic/edn-raw"] = edn_raw
                node["stanza/original-edn-raw"] = edn_raw

            content.append(node)
            continue

        # Lossless prose fallback
        content.append({
            "ast/type": ":ast/utterance",
            "token/tag": tok.tag,
            "token/payload": tok.payload,
            "token/raw": tok.raw,
        })
        idx += 1

    coord_index: dict[str, dict[str, Any]] = {}
    boundary_index: dict[str, list[dict[str, Any]]] = {}

    for node in content:
        if "coordinate" in node:
            coord_index[node["coordinate"]] = node
        if node.get("stanza/type") == ":boundary":
            tgt = node.get(":boundary/target") or node.get("boundary/target")
            if tgt:
                boundary_index.setdefault(tgt, []).append(node)

    return {
        "ast/type": ":ast/document",
        "metadata": metadata,
        "content": content,
        "ast.node/content": content,
        "coordinate-index": coord_index,
        "boundary-index": boundary_index,
        "frontmatter/raw": fm_raw,
        "frontmatter/original-metadata": dict(metadata),
    }
