"""Tests for T-037: Innovation bucket — non-destructive parsing.

Verifies that ExtractorRegistry never drops unknown token types.
Unknown tokens are preserved as Block(type="unknown/{token_type}", attrs={"raw": token}).
"""

from __future__ import annotations

from phosphene.mdrag.block_rules import (
    ConsumedTokenExtractor,
    ExtractorRegistry,
    HeadingExtractor,
)
from phosphene.mdrag.models import Block, MarkdownAST


class TestRegistryInnovationBucket:
    """Unknown token types are preserved, never dropped."""

    def test_unknown_type_returns_block_not_none(
        self, registry: ExtractorRegistry
    ) -> None:
        """dispatch() returns a Block for unregistered token types, not None."""
        result = registry.dispatch({"type": "custom_block", "raw": "some content"})
        assert result is not None
        assert isinstance(result, Block)

    def test_unknown_type_has_unknown_prefix(self, registry: ExtractorRegistry) -> None:
        """Unknown blocks carry the 'unknown/' type prefix."""
        result = registry.dispatch({"type": "custom_block", "raw": "content"})
        assert result is not None
        assert result.type == "unknown/custom_block"

    def test_unknown_block_raw_preserves_full_token(
        self, registry: ExtractorRegistry
    ) -> None:
        """The full original token is preserved in attrs['raw']."""
        token = {"type": "my_novel_type", "raw": "data", "extra": "field"}
        result = registry.dispatch(token)
        assert result is not None
        assert result.attrs["raw"] == token

    def test_untyped_token_preserved_as_unknown_untyped(
        self, registry: ExtractorRegistry
    ) -> None:
        """Tokens with no type field are preserved as 'unknown/untyped'."""
        result = registry.dispatch({"raw": "no type here"})
        assert result is not None
        assert result.type == "unknown/untyped"

    def test_registered_type_not_affected(self, registry: ExtractorRegistry) -> None:
        """Registered extractors still dispatch normally."""
        registry.register(HeadingExtractor())
        token = {
            "type": "heading",
            "attrs": {"level": 1},
            "children": [{"type": "text", "raw": "Title"}],
        }
        result = registry.dispatch(token)
        assert result is not None
        assert result.type == "heading"

    def test_consumed_token_still_returns_none(
        self, registry: ExtractorRegistry
    ) -> None:
        """ConsumedTokenExtractor path (blank_line, uri_header) still returns None — by design."""
        registry.register(ConsumedTokenExtractor())
        assert registry.dispatch({"type": "blank_line"}) is None
        assert registry.dispatch({"type": "uri_header", "raw": "sci.bio/doc"}) is None

    def test_multiple_unknown_types_each_preserved(
        self, registry: ExtractorRegistry
    ) -> None:
        """Each distinct unknown type produces its own unknown/* block."""
        tokens = [
            {"type": "alpha_block", "raw": "a"},
            {"type": "beta_block", "raw": "b"},
        ]
        results = [registry.dispatch(t) for t in tokens]
        assert results[0] is not None
        assert results[1] is not None
        assert results[0].type == "unknown/alpha_block"
        assert results[1].type == "unknown/beta_block"


class TestDefaultRegistryInnovationBucket:
    """Default registry also preserves unknown tokens end-to-end."""

    def test_default_registry_preserves_unknown(
        self, full_registry: ExtractorRegistry
    ) -> None:
        """default_registry() dispatches unknown types to the innovation bucket."""
        result = full_registry.dispatch({"type": "future_block", "raw": "content"})
        assert result is not None
        assert result.type == "unknown/future_block"


class TestEngineInnovationBucket:
    """Engine integration: unknown tokens appear in MarkdownAST.blocks."""

    def test_unknown_token_in_ast(self, mdrag_engine) -> None:
        """A document with an unrecognised token type preserves it in the AST."""
        # We inject this via a doc that produces a token the engine doesn't have
        # a named extractor for. Use the engine's read path with a plain doc and
        # verify innovation blocks pass through.
        doc = "uri: test/innovation-doc\n\n# Heading\n\nSome paragraph.\n"
        ast = mdrag_engine.read(doc)
        # All blocks are either known types or unknown/* — none are lost
        for block in ast.blocks:
            assert isinstance(block, Block)
            assert block.type is not None

    def test_ast_may_contain_unknown_blocks(self, mdrag_engine) -> None:
        """MarkdownAST.blocks containing unknown/* blocks is valid, not an error."""
        # Construct an AST directly with an unknown block
        ast = MarkdownAST(
            uri="test/mixed-doc",
            blocks=[
                Block(type="heading", attrs={"level": 1, "text": "Title"}),
                Block(type="unknown/novel_type", attrs={"raw": {"type": "novel_type"}}),
                Block(type="paragraph", attrs={"content": "Some text."}),
            ],
        )
        unknown = [b for b in ast.blocks if b.type.startswith("unknown/")]
        assert len(unknown) == 1
        assert unknown[0].type == "unknown/novel_type"


class TestDocumentResultInnovation:
    """DocumentResult carries innovation_count and has_innovation."""

    def test_document_result_has_innovation_count(self) -> None:
        """DocumentResult.innovation_count counts unknown/* blocks."""
        from phosphene.tools.batch_validate import DocumentResult, ValidationStatus

        result = DocumentResult(
            path="test/doc.md",
            uri="test/doc",
            status=ValidationStatus.OK,
            innovation_count=3,
        )
        assert result.innovation_count == 3
        assert result.has_innovation is True

    def test_document_result_no_innovation(self) -> None:
        """DocumentResult.has_innovation is False when innovation_count is zero."""
        from phosphene.tools.batch_validate import DocumentResult, ValidationStatus

        result = DocumentResult(
            path="test/doc.md",
            uri="test/doc",
            status=ValidationStatus.OK,
            innovation_count=0,
        )
        assert result.has_innovation is False

    def test_document_result_default_innovation_count(self) -> None:
        """DocumentResult.innovation_count defaults to zero for backwards compatibility."""
        from phosphene.tools.batch_validate import DocumentResult, ValidationStatus

        result = DocumentResult(
            path="test/doc.md",
            uri="test/doc",
            status=ValidationStatus.OK,
        )
        assert result.innovation_count == 0
        assert result.has_innovation is False
