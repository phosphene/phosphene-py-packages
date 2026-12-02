"""Tests for ExtractorRegistry and default_registry factory."""

from __future__ import annotations

from phosphene.mdrag.block_rules import (
    ConsumedTokenExtractor,
    ExtractorRegistry,
    HeadingExtractor,
    ListExtractor,
    ParagraphExtractor,
)
from phosphene.mdrag.models import Block


class TestExtractorRegistryRegistration:
    """Tests for ExtractorRegistry.register and is_registered."""

    def test_empty_registry_has_no_types(self, registry: ExtractorRegistry) -> None:
        """A newly created registry has no registered token types."""
        assert registry.is_registered("heading") is False

    def test_register_makes_type_available(self, registry: ExtractorRegistry) -> None:
        """Registering an extractor makes its token type available."""
        registry.register(HeadingExtractor())
        assert registry.is_registered("heading") is True

    def test_register_covers_all_handled_types(
        self, registry: ExtractorRegistry
    ) -> None:
        """Registering an extractor registers all types in its handles set."""
        extractor = ConsumedTokenExtractor()
        registry.register(extractor)
        for token_type in extractor.handles:
            assert registry.is_registered(token_type) is True

    def test_later_registration_replaces_earlier(
        self, registry: ExtractorRegistry
    ) -> None:
        """Re-registering a token type replaces the previous extractor without error."""
        registry.register(HeadingExtractor())
        registry.register(HeadingExtractor())
        assert registry.is_registered("heading") is True


class TestExtractorRegistryDispatch:
    """Tests for ExtractorRegistry.dispatch routing and None handling."""

    def test_dispatch_heading_returns_heading_block(
        self, registry: ExtractorRegistry
    ) -> None:
        """Dispatch routes heading tokens to HeadingExtractor."""
        registry.register(HeadingExtractor())
        token = {
            "type": "heading",
            "attrs": {"level": 1},
            "children": [{"type": "text", "raw": "Title"}],
        }
        result = registry.dispatch(token)
        assert isinstance(result, Block)
        assert result.type == "heading"

    def test_dispatch_paragraph_returns_paragraph_block(
        self, registry: ExtractorRegistry
    ) -> None:
        """Dispatch routes paragraph tokens to ParagraphExtractor."""
        registry.register(ParagraphExtractor())
        token = {"type": "paragraph", "children": [{"type": "text", "raw": "Content."}]}
        result = registry.dispatch(token)
        assert isinstance(result, Block)
        assert result.type == "paragraph"

    def test_dispatch_list_returns_list_block(
        self, registry: ExtractorRegistry
    ) -> None:
        """Dispatch routes list tokens to ListExtractor."""
        registry.register(ListExtractor())
        token = {
            "type": "list",
            "attrs": {"ordered": False},
            "children": [
                {
                    "type": "list_item",
                    "children": [
                        {
                            "type": "paragraph",
                            "children": [{"type": "text", "raw": "Item"}],
                        }
                    ],
                }
            ],
        }
        result = registry.dispatch(token)
        assert isinstance(result, Block)
        assert result.type == "list"

    def test_dispatch_unregistered_type_returns_innovation_block(
        self, registry: ExtractorRegistry
    ) -> None:
        """Dispatch returns an innovation block for token types with no registered extractor.

        FKA non-destructive parsing rule: unknown types are never dropped.
        """
        result = registry.dispatch({"type": "unknown_type"})
        assert result is not None
        assert result.type == "unknown/unknown_type"

    def test_dispatch_empty_token_returns_innovation_block(
        self, registry: ExtractorRegistry
    ) -> None:
        """Dispatch returns an innovation block for tokens with no type field."""
        result = registry.dispatch({})
        assert result is not None
        assert result.type == "unknown/untyped"

    def test_dispatch_consumed_token_returns_none(
        self, registry: ExtractorRegistry
    ) -> None:
        """Dispatch returns None for consumed tokens (blank_line, uri_header)."""
        registry.register(ConsumedTokenExtractor())
        assert registry.dispatch({"type": "blank_line"}) is None
        assert registry.dispatch({"type": "uri_header", "raw": "sci.bio/doc"}) is None


class TestDefaultRegistry:
    """Tests for the default_registry() factory and its end-to-end dispatch."""

    def test_heading_registered(self, full_registry: ExtractorRegistry) -> None:
        """Default registry has heading registered."""
        assert full_registry.is_registered("heading") is True

    def test_paragraph_registered(self, full_registry: ExtractorRegistry) -> None:
        """Default registry has paragraph registered."""
        assert full_registry.is_registered("paragraph") is True

    def test_list_registered(self, full_registry: ExtractorRegistry) -> None:
        """Default registry has list registered."""
        assert full_registry.is_registered("list") is True

    def test_coordinate_registered(self, full_registry: ExtractorRegistry) -> None:
        """Default registry has coordinate registered."""
        assert full_registry.is_registered("coordinate") is True

    def test_uri_header_registered(self, full_registry: ExtractorRegistry) -> None:
        """Default registry has uri_header registered as consumed."""
        assert full_registry.is_registered("uri_header") is True

    def test_blank_line_registered(self, full_registry: ExtractorRegistry) -> None:
        """Default registry has blank_line registered as consumed."""
        assert full_registry.is_registered("blank_line") is True

    def test_dispatches_heading_end_to_end(
        self, full_registry: ExtractorRegistry
    ) -> None:
        """Default registry dispatches a heading token to a correct Block."""
        token = {
            "type": "heading",
            "attrs": {"level": 2},
            "children": [{"type": "text", "raw": "Section"}],
        }
        result = full_registry.dispatch(token)
        assert isinstance(result, Block)
        assert result.type == "heading"
        assert result.attrs["level"] == 2
        assert result.attrs["text"] == "Section"

    def test_dispatches_coordinate_paragraph(
        self, full_registry: ExtractorRegistry
    ) -> None:
        """Default registry promotes a bare-coordinate paragraph to type='coordinate'."""
        token = {
            "type": "paragraph",
            "children": [{"type": "text", "raw": "{:sci.bio/levin-v1}"}],
        }
        result = full_registry.dispatch(token)
        assert isinstance(result, Block)
        assert result.type == "coordinate"
        assert result.attrs["value"] == "sci.bio/levin-v1"
