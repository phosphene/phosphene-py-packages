"""Unit tests for BlockSchema and BlockSchemaRegistry.

Formalizes unit-level decisions around axiomatic validation, example generation,
and namespace-scoped discovery. These tests ensure that the "Innovation Bucket"
(OWA) is preserved during validation and that required attributes are
correctly gated.
"""

from __future__ import annotations

import pytest

from phosphene.mdrag.models import Block
from phosphene.mdrag.schema import AttrSpec, BlockSchema, BlockSchemaRegistry


@pytest.fixture
def wiki_registry():
    """A registry pre-loaded with a sample wiki schema."""
    reg = BlockSchemaRegistry()
    reg.register(
        BlockSchema(
            type="wiki/wit",
            attrs={
                "content": AttrSpec(
                    type_name="str", required=True, description="The aphorism."
                ),
                "intent": AttrSpec(
                    type_name="str", required=False, description="Optional intent."
                ),
            },
            example={"content": "Axiomatic integrity is non-negotiable."},
        )
    )
    return reg


def test_schema_validation_success(wiki_registry):
    """Verify that a block matching the schema passes validation."""
    block = Block(type="wiki/wit", attrs={"content": "Test content"})
    errors = wiki_registry.validate_block(block)
    assert not errors


def test_schema_validation_missing_required(wiki_registry):
    """Verify that missing required attributes trigger an error."""
    block = Block(type="wiki/wit", attrs={"intent": "summarization"})
    errors = wiki_registry.validate_block(block)
    assert len(errors) == 1
    assert "missing required attr 'content'" in errors[0]


def test_schema_owa_preservation(wiki_registry):
    """Verify that unknown attributes are allowed in blocks (Innovation Bucket)."""
    block = Block(
        type="wiki/wit", attrs={"content": "Known", "unknown_field": "Preserved"}
    )
    errors = wiki_registry.validate_block(block)
    assert not errors
    assert block.attrs["unknown_field"] == "Preserved"


def test_example_generation(wiki_registry):
    """Verify that a schema can generate a valid example block."""
    schema = wiki_registry.get("wiki/wit")
    block = schema.generate_example()
    assert block.type == "wiki/wit"
    assert block.attrs["content"] == "Axiomatic integrity is non-negotiable."
    assert not schema.validate_block(block)


def test_registry_namespace_query(wiki_registry):
    """Verify that the registry can filter types by namespace."""
    types = wiki_registry.types_for_namespace("wiki")
    assert "wiki/wit" in types
    assert len(types) == 1


def test_unregistered_type_error(wiki_registry):
    """Verify that validating an unregistered type returns a specific error."""
    block = Block(type="alien/uap", attrs={})
    errors = wiki_registry.validate_block(block)
    assert len(errors) == 1
    assert "is not registered" in errors[0]
