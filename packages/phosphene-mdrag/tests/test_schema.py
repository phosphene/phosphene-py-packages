"""Tests for T-038: BlockSchemaRegistry — the axiomatic layer.

The schema is an axiom. The registry is the axiomatic system.
The validator is the proof engine. The generator proves the axiom
is not empty by constructing valid instances from it.
"""

from __future__ import annotations

import pytest

from phosphene.mdrag.models import Block
from phosphene.mdrag.schema import (
    AttrSpec,
    BlockSchema,
    BlockSchemaRegistry,
    core_registry,
)

# ---------------------------------------------------------------------------
# AttrSpec
# ---------------------------------------------------------------------------


class TestAttrSpec:
    """AttrSpec is the specification for a single block attribute."""

    def test_required_attr_by_default(self) -> None:
        """AttrSpec is required unless explicitly set otherwise."""
        spec = AttrSpec(type_name="str")
        assert spec.required is True

    def test_optional_attr(self) -> None:
        """AttrSpec can be marked optional."""
        spec = AttrSpec(type_name="str", required=False)
        assert spec.required is False

    def test_constraints_default_empty(self) -> None:
        """AttrSpec constraints default to an empty dict."""
        spec = AttrSpec(type_name="int")
        assert spec.constraints == {}

    def test_constraints_stored(self) -> None:
        """AttrSpec stores constraints for downstream use."""
        spec = AttrSpec(type_name="int", constraints={"min": 1, "max": 6})
        assert spec.constraints["min"] == 1
        assert spec.constraints["max"] == 6


# ---------------------------------------------------------------------------
# BlockSchema
# ---------------------------------------------------------------------------


class TestBlockSchema:
    """BlockSchema is the full schema for one block type."""

    def _heading_schema(self) -> BlockSchema:
        """Canonical heading schema for testing."""
        return BlockSchema(
            type="core/heading",
            attrs={
                "level": AttrSpec(type_name="int", constraints={"min": 1, "max": 6}),
                "text": AttrSpec(type_name="str", constraints={"non_empty": True}),
            },
            description="A heading block with level and text.",
            example={"level": 1, "text": "Introduction"},
        )

    def test_namespace_extracted(self) -> None:
        """BlockSchema.namespace returns the prefix before the first slash."""
        schema = self._heading_schema()
        assert schema.namespace == "core"

    def test_namespace_dotted(self) -> None:
        """Dotted namespaces like sci.bio are preserved correctly."""
        schema = BlockSchema(
            type="sci.bio/thesis",
            attrs={"content": AttrSpec(type_name="str")},
        )
        assert schema.namespace == "sci.bio"

    def test_validate_block_valid(self) -> None:
        """validate_block returns no errors for a well-formed block."""
        schema = self._heading_schema()
        block = Block(type="core/heading", attrs={"level": 2, "text": "Section"})
        errors = schema.validate_block(block)
        assert errors == []

    def test_validate_block_missing_required(self) -> None:
        """validate_block returns errors for missing required attrs."""
        schema = self._heading_schema()
        block = Block(type="core/heading", attrs={"level": 2})
        errors = schema.validate_block(block)
        assert any("text" in e for e in errors)

    def test_validate_block_all_missing(self) -> None:
        """validate_block reports all missing required attrs."""
        schema = self._heading_schema()
        block = Block(type="core/heading", attrs={})
        errors = schema.validate_block(block)
        assert len(errors) == 2

    def test_generate_example_returns_block(self) -> None:
        """generate_example returns a Block with the schema's example attrs."""
        schema = self._heading_schema()
        block = schema.generate_example()
        assert isinstance(block, Block)
        assert block.type == "core/heading"

    def test_generate_example_attrs_match(self) -> None:
        """generate_example attrs match the schema's declared example."""
        schema = self._heading_schema()
        block = schema.generate_example()
        assert block.attrs["level"] == 1
        assert block.attrs["text"] == "Introduction"

    def test_generate_example_is_valid(self) -> None:
        """generate_example produces a block that passes its own schema validation."""
        schema = self._heading_schema()
        block = schema.generate_example()
        assert schema.validate_block(block) == []


# ---------------------------------------------------------------------------
# BlockSchemaRegistry
# ---------------------------------------------------------------------------


class TestBlockSchemaRegistry:
    """BlockSchemaRegistry is the global axiomatic system."""

    @pytest.fixture()
    def reg(self) -> BlockSchemaRegistry:
        """A fresh empty registry."""
        return BlockSchemaRegistry()

    @pytest.fixture()
    def heading_schema(self) -> BlockSchema:
        """A minimal heading schema."""
        return BlockSchema(
            type="core/heading",
            attrs={
                "level": AttrSpec(type_name="int"),
                "text": AttrSpec(type_name="str"),
            },
            example={"level": 1, "text": "Title"},
        )

    def test_empty_registry_returns_none(self, reg: BlockSchemaRegistry) -> None:
        """get() returns None on an empty registry."""
        assert reg.get("core/heading") is None

    def test_register_and_get(
        self, reg: BlockSchemaRegistry, heading_schema: BlockSchema
    ) -> None:
        """Registered schemas are retrievable by type string."""
        reg.register(heading_schema)
        assert reg.get("core/heading") is heading_schema

    def test_bare_alias_resolves(
        self, reg: BlockSchemaRegistry, heading_schema: BlockSchema
    ) -> None:
        """Bare type strings resolve to their core/ canonical form."""
        reg.register(heading_schema)
        assert reg.get("heading") is heading_schema

    def test_all_types_empty(self, reg: BlockSchemaRegistry) -> None:
        """all_types() returns empty list on an empty registry."""
        assert reg.all_types() == []

    def test_all_types_after_registration(
        self, reg: BlockSchemaRegistry, heading_schema: BlockSchema
    ) -> None:
        """all_types() lists registered type strings."""
        reg.register(heading_schema)
        assert "core/heading" in reg.all_types()

    def test_types_for_namespace(self, reg: BlockSchemaRegistry) -> None:
        """types_for_namespace() filters by namespace prefix."""
        reg.register(BlockSchema(type="core/heading", attrs={}, example={}))
        reg.register(BlockSchema(type="core/paragraph", attrs={}, example={}))
        reg.register(BlockSchema(type="sci.bio/thesis", attrs={}, example={}))
        core_types = reg.types_for_namespace("core")
        assert "core/heading" in core_types
        assert "core/paragraph" in core_types
        assert "sci.bio/thesis" not in core_types

    def test_validate_block_unknown_type(self, reg: BlockSchemaRegistry) -> None:
        """validate_block returns an error for types not in the registry."""
        block = Block(type="core/heading", attrs={"level": 1, "text": "Hi"})
        errors = reg.validate_block(block)
        assert any("not registered" in e for e in errors)

    def test_validate_block_valid(
        self, reg: BlockSchemaRegistry, heading_schema: BlockSchema
    ) -> None:
        """validate_block returns no errors for a conforming block."""
        reg.register(heading_schema)
        block = Block(type="core/heading", attrs={"level": 1, "text": "Hi"})
        assert reg.validate_block(block) == []

    def test_validate_block_missing_attr(
        self, reg: BlockSchemaRegistry, heading_schema: BlockSchema
    ) -> None:
        """validate_block returns errors when required attrs are absent."""
        reg.register(heading_schema)
        block = Block(type="core/heading", attrs={"level": 1})
        errors = reg.validate_block(block)
        assert any("text" in e for e in errors)

    def test_registration_is_additive(self, reg: BlockSchemaRegistry) -> None:
        """Registering a new schema does not affect existing schemas."""
        s1 = BlockSchema(type="core/heading", attrs={}, example={})
        s2 = BlockSchema(type="sci.bio/thesis", attrs={}, example={})
        reg.register(s1)
        reg.register(s2)
        assert reg.get("core/heading") is s1
        assert reg.get("sci.bio/thesis") is s2


# ---------------------------------------------------------------------------
# core_registry factory — the four axioms
# ---------------------------------------------------------------------------


class TestCoreRegistry:
    """core_registry() produces the four canonical core schemas."""

    def test_heading_registered(self) -> None:
        """core_registry includes core/heading."""
        reg = core_registry()
        assert reg.get("core/heading") is not None

    def test_paragraph_registered(self) -> None:
        """core_registry includes core/paragraph."""
        reg = core_registry()
        assert reg.get("core/paragraph") is not None

    def test_list_registered(self) -> None:
        """core_registry includes core/list."""
        reg = core_registry()
        assert reg.get("core/list") is not None

    def test_coordinate_registered(self) -> None:
        """core_registry includes core/coordinate."""
        reg = core_registry()
        assert reg.get("core/coordinate") is not None

    def test_heading_example_is_valid(self) -> None:
        """core/heading generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("core/heading")
        assert schema is not None
        block = schema.generate_example()
        assert reg.validate_block(block) == []

    def test_paragraph_example_is_valid(self) -> None:
        """core/paragraph generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("core/paragraph")
        assert schema is not None
        block = schema.generate_example()
        assert reg.validate_block(block) == []

    def test_list_example_is_valid(self) -> None:
        """core/list generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("core/list")
        assert schema is not None
        block = schema.generate_example()
        assert reg.validate_block(block) == []

    def test_coordinate_example_is_valid(self) -> None:
        """core/coordinate generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("core/coordinate")
        assert schema is not None
        block = schema.generate_example()
        assert reg.validate_block(block) == []

    def test_bare_heading_alias_resolves(self) -> None:
        """core_registry resolves bare 'heading' to core/heading."""
        reg = core_registry()
        assert reg.get("heading") is reg.get("core/heading")

    def test_all_core_axioms_present(self) -> None:
        """core_registry has exactly seven core type schemas."""
        reg = core_registry()
        core_types = reg.types_for_namespace("core")
        assert set(core_types) == {
            "core/heading",
            "core/paragraph",
            "core/narrative",
            "core/list",
            "core/coordinate",
            "core/code",
            "core/table",
        }


# ---------------------------------------------------------------------------
# biol/ namespace — behavioral and evolutionary biology (T-038, registered 2026-05-13)
# ---------------------------------------------------------------------------


class TestBiolRegistry:
    """biol/ namespace schemas are registered in core_registry()."""

    _FORMAL_TYPES = {
        "biol/thesis",
        "biol/evidence",
        "biol/gap",
        "biol/implication",
        "biol/genealogy",
        "biol/morphism",
        "biol/formalism",
        "biol/formalism-lineage",
        "biol/predication",
    }
    _CONVENTIONAL_TYPES = {
        "biol/prose",
        "biol/annotation",
        "biol/citations",
    }

    def test_all_biol_types_registered(self) -> None:
        """core_registry includes all 12 biol/ types."""
        reg = core_registry()
        biol_types = set(reg.types_for_namespace("biol"))
        assert biol_types == self._FORMAL_TYPES | self._CONVENTIONAL_TYPES

    def test_formal_biol_types_have_F_posture(self) -> None:
        """All nine Formal biol types carry posture='F'."""
        reg = core_registry()
        for type_str in self._FORMAL_TYPES:
            schema = reg.get(type_str)
            assert schema is not None, f"{type_str} not registered"
            assert schema.posture == "F", f"{type_str} should be posture F"

    def test_conventional_biol_types_have_C_posture(self) -> None:
        """All three Conventional biol types carry posture='C'."""
        reg = core_registry()
        for type_str in self._CONVENTIONAL_TYPES:
            schema = reg.get(type_str)
            assert schema is not None, f"{type_str} not registered"
            assert schema.posture == "C", f"{type_str} should be posture C"

    def test_biol_thesis_example_is_valid(self) -> None:
        """biol/thesis generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("biol/thesis")
        assert schema is not None
        assert reg.validate_block(schema.generate_example()) == []

    def test_biol_evidence_example_is_valid(self) -> None:
        """biol/evidence generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("biol/evidence")
        assert schema is not None
        assert reg.validate_block(schema.generate_example()) == []

    def test_biol_gap_example_is_valid(self) -> None:
        """biol/gap generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("biol/gap")
        assert schema is not None
        assert reg.validate_block(schema.generate_example()) == []

    def test_biol_implication_example_is_valid(self) -> None:
        """biol/implication generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("biol/implication")
        assert schema is not None
        assert reg.validate_block(schema.generate_example()) == []

    def test_biol_implication_requires_domain(self) -> None:
        """biol/implication validate_block() fails when domain is absent."""
        from phosphene.mdrag.models import Block

        reg = core_registry()
        block = Block(type="biol/implication", attrs={"content": "Some implication."})
        errors = reg.validate_block(block)
        assert any("domain" in e for e in errors)

    def test_biol_genealogy_requires_builds_on(self) -> None:
        """biol/genealogy validate_block() fails when builds_on is absent."""
        from phosphene.mdrag.models import Block

        reg = core_registry()
        block = Block(type="biol/genealogy", attrs={})
        errors = reg.validate_block(block)
        assert any("builds_on" in e for e in errors)

    def test_biol_morphism_requires_type_and_scope(self) -> None:
        """biol/morphism validate_block() fails when type or scope is absent."""
        from phosphene.mdrag.models import Block

        reg = core_registry()
        block = Block(type="biol/morphism", attrs={"type": "forgetful"})
        errors = reg.validate_block(block)
        assert any("scope" in e for e in errors)

    def test_biol_formalism_lineage_requires_origin_and_target(self) -> None:
        """biol/formalism-lineage validate_block() fails when origin or target is absent."""
        from phosphene.mdrag.models import Block

        reg = core_registry()
        block = Block(type="biol/formalism-lineage", attrs={"target": "biol/levin#x"})
        errors = reg.validate_block(block)
        assert any("origin" in e for e in errors)

    def test_all_biol_examples_valid(self) -> None:
        """Every biol/ registered schema produces a valid example block."""
        reg = core_registry()
        for type_str in self._FORMAL_TYPES | self._CONVENTIONAL_TYPES:
            schema = reg.get(type_str)
            assert schema is not None, f"{type_str} not registered"
            errors = reg.validate_block(schema.generate_example())
            assert errors == [], f"{type_str} example failed: {errors}"


# ---------------------------------------------------------------------------
# paleo/ namespace — paleoanthropology and human origins (T-038, registered 2026-05-13)
# ---------------------------------------------------------------------------


class TestPaleoRegistry:
    """paleo/ namespace schemas are registered in core_registry()."""

    _FORMAL_TYPES = {
        "paleo/thesis",
        "paleo/evidence",
        "paleo/gap",
        "paleo/implication",
    }
    _CONVENTIONAL_TYPES = {
        "paleo/prose",
        "paleo/citations",
        "paleo/annotation",
    }

    def test_all_paleo_types_registered(self) -> None:
        """core_registry includes all 7 paleo/ types."""
        reg = core_registry()
        paleo_types = set(reg.types_for_namespace("paleo"))
        assert paleo_types == self._FORMAL_TYPES | self._CONVENTIONAL_TYPES

    def test_formal_paleo_types_have_F_posture(self) -> None:
        """All four Formal paleo types carry posture='F'."""
        reg = core_registry()
        for type_str in self._FORMAL_TYPES:
            schema = reg.get(type_str)
            assert schema is not None, f"{type_str} not registered"
            assert schema.posture == "F", f"{type_str} should be posture F"

    def test_conventional_paleo_types_have_C_posture(self) -> None:
        """All three Conventional paleo types carry posture='C'."""
        reg = core_registry()
        for type_str in self._CONVENTIONAL_TYPES:
            schema = reg.get(type_str)
            assert schema is not None, f"{type_str} not registered"
            assert schema.posture == "C", f"{type_str} should be posture C"

    def test_paleo_implication_requires_domain(self) -> None:
        """paleo/implication validate_block() fails when domain is absent."""
        from phosphene.mdrag.models import Block

        reg = core_registry()
        block = Block(type="paleo/implication", attrs={"content": "Some implication."})
        errors = reg.validate_block(block)
        assert any("domain" in e for e in errors)

    def test_all_paleo_examples_valid(self) -> None:
        """Every paleo/ registered schema produces a valid example block."""
        reg = core_registry()
        for type_str in self._FORMAL_TYPES | self._CONVENTIONAL_TYPES:
            schema = reg.get(type_str)
            assert schema is not None, f"{type_str} not registered"
            errors = reg.validate_block(schema.generate_example())
            assert errors == [], f"{type_str} example failed: {errors}"


# ---------------------------------------------------------------------------
# realization/ namespace — mapping theory to code (T-194)
# ---------------------------------------------------------------------------


class TestRealizationRegistry:
    """realization/ namespace schemas are registered in core_registry()."""

    def test_realization_claim_registered(self) -> None:
        """core_registry includes realization/claim."""
        reg = core_registry()
        schema = reg.get("realization/claim")
        assert schema is not None
        assert schema.posture == "F"

    def test_realization_claim_example_is_valid(self) -> None:
        """realization/claim generate_example() passes its own validation."""
        reg = core_registry()
        schema = reg.get("realization/claim")
        assert schema is not None
        block = schema.generate_example()
        assert reg.validate_block(block) == []
