from phosphene.mdrag.models import Block, MarkdownAST
from phosphene.mdrag.morphism import MorphicLens, MorphismRegistry


def test_morphic_lens_heading_trigger() -> None:
    """Lens correctly triggers on specific heading levels and texts."""
    lens = MorphicLens(
        name="convention/lab-protocol",
        trigger={"type": "heading", "level": 2, "text": "Setup"},
        selectors={},
    )

    # Valid AST
    ast_valid = MarkdownAST(
        uri="tests/demo",
        blocks=[
            Block(type="paragraph", attrs={"content": "Intro"}),
            Block(type="heading", attrs={"level": 2, "text": "Setup"}),
        ],
    )
    result = lens.project(ast_valid)
    assert result is not None
    assert result.convention == "convention/lab-protocol"

    # Invalid AST
    ast_invalid = MarkdownAST(
        uri="tests/demo-bad",
        blocks=[
            Block(type="heading", attrs={"level": 1, "text": "Setup"}),
            Block(type="heading", attrs={"level": 2, "text": "Not Setup"}),
        ],
    )
    assert lens.project(ast_invalid) is None


def test_morphic_lens_selectors() -> None:
    """Lens correctly projects fields using the provided selectors."""
    from phosphene.mdrag.models import Metadata

    lens = MorphicLens(
        name="convention/lab-protocol",
        trigger={"type": "heading", "level": 2, "text": "Setup"},
        selectors={
            "doc_id": "metadata.id",
            "setup_text": "heading.text",
        },
    )

    ast = MarkdownAST(
        uri="tests/demo",
        metadata=Metadata(id="demo-id", uri="tests/demo"),
        blocks=[
            Block(type="heading", attrs={"level": 2, "text": "Setup"}),
        ],
    )

    result = lens.project(ast)
    assert result is not None
    assert result.convention == "convention/lab-protocol"
    assert result.doc_id == "demo-id"
    assert result.setup_text == "Setup"


def test_registry_pipeline() -> None:
    """Registry correctly applies all registered lenses."""
    registry = MorphismRegistry()
    lens1 = MorphicLens(
        name="convention/a",
        trigger={"type": "heading", "level": 1, "text": "A"},
        selectors={},
    )
    lens2 = MorphicLens(
        name="convention/b",
        trigger={"type": "heading", "level": 1, "text": "B"},
        selectors={},
    )
    registry.register("convention/a", lens1)
    registry.register("convention/b", lens2)

    ast = MarkdownAST(
        uri="test/multi",
        blocks=[Block(type="heading", attrs={"level": 1, "text": "B"})],
    )

    capabilities = registry.discover(ast)
    assert "convention/a" not in capabilities
    assert "convention/b" in capabilities
