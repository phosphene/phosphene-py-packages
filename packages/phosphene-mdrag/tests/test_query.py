"""Unit tests for the Discovery DSL."""

from phosphene.mdrag.models import Block, MarkdownAST
from phosphene.mdrag.query import BlockQuery


def test_block_query_matches_type():
    b = Block(type="heading", attrs={"level": 1, "text": "Hello"})
    q = BlockQuery(type="heading")
    assert b.matches(q)

    q2 = BlockQuery(type="paragraph")
    assert not b.matches(q2)


def test_block_query_matches_attrs():
    b = Block(type="heading", attrs={"level": 1, "text": "Hello"})
    q = BlockQuery(attrs={"level": 1})
    assert b.matches(q)

    q2 = BlockQuery(attrs={"level": 2})
    assert not b.matches(q2)


def test_block_query_matches_text_regex():
    b = Block(type="paragraph", attrs={"content": "The quick brown fox."})
    q = BlockQuery(text_regex="quick.*fox")
    assert b.matches(q)

    q2 = BlockQuery(text_regex="lazy.*dog")
    assert not b.matches(q2)


def test_ast_find_blocks():
    ast = MarkdownAST(
        uri="test/doc",
        blocks=[
            Block(type="heading", attrs={"level": 1, "text": "T1"}),
            Block(type="paragraph", attrs={"content": "P1"}),
            Block(type="heading", attrs={"level": 2, "text": "T2"}),
        ],
    )

    headings = ast.find_blocks(BlockQuery(type="heading"))
    assert len(headings) == 2
    assert headings[0].attrs["text"] == "T1"
    assert headings[1].attrs["text"] == "T2"


def test_ast_select_legacy_format():
    ast = MarkdownAST(
        uri="test/doc",
        blocks=[
            Block(type="heading", attrs={"level": 1, "text": "T1"}),
            Block(type="paragraph", attrs={"content": "P1"}),
            Block(type="paragraph", attrs={"content": "P2"}),
        ],
    )

    # Simple type.field
    assert ast.select("heading.text") == "T1"

    # Positional legacy: paragraph.2
    assert ast.select("paragraph.2.content") == "P2"

    # Metadata
    from phosphene.mdrag.models import Metadata

    meta = Metadata(id="test/doc", tags=["a", "b"])
    ast_with_meta = MarkdownAST(uri="test/doc", metadata=meta, blocks=ast.blocks)
    assert ast_with_meta.select("metadata.id") == "test/doc"
    assert ast_with_meta.select("metadata.tags") == ["a", "b"]
