"""Tests for phosphene.mdrag.formalism — frontmatter-native formalism block.

Covers the three-class architecture:
- FormalismEntry: from_dict(), is_valid(), to_dict()
- FormalismResult: has_content(), to_dict()
- FormalismReader: read() — frontmatter-based; no body parsing
- FormalismWriter: write(), add_entry() — shadow-patch path
- FormalismRenderer: render(), render_entry() — pure markdown generation
- Schema: wiki/formalism registered in core_registry()

All tests use real markdown files via tmp_path fixtures or in-memory
FrontmatterResult construction. No regex. No raw AST block construction.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from phosphene.mdrag.formalism import (
    FORMALISM_HEADINGS,
    FORMALISMS_KEY,
    KNOWN_FIELDS,
    FormalismEntry,
    FormalismReader,
    FormalismRenderer,
    FormalismResult,
    FormalismWriter,
)
from phosphene.mdrag.schema import core_registry

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_doc(tmp_path: Path, frontmatter_extra: str = "", body: str = "") -> Path:
    """Write a minimal wiki markdown document to tmp_path.

    Args:
        tmp_path: Pytest-provided temporary directory.
        frontmatter_extra: Additional YAML lines to inject after the uri line.
        body: Document body content after the frontmatter block.

    Returns:
        Path to the written document.
    """
    path = tmp_path / "test-doc.md"
    path.write_text(
        f"---\nuri: phys/test-doc\nid: test-doc\ntitle: Test\n{frontmatter_extra}\n---\n\n{body}",
        encoding="utf-8",
    )
    return path


def _entry(
    name: str = "H-Theorem",
    expression: str = "dH/dt ≤ 0",
    operational_role: str = "H decreases monotonically.",
    tension: str = "Requires Stosszahlansatz.",
    **kwargs: Any,
) -> FormalismEntry:
    """Build a minimal valid FormalismEntry.

    Args:
        name: Entry name.
        expression: Mathematical expression.
        operational_role: What the formula does.
        tension: Where the formalism fails.
        **kwargs: Additional fields passed to FormalismEntry.

    Returns:
        A valid FormalismEntry instance.
    """
    return FormalismEntry(
        name=name,
        expression=expression,
        operational_role=operational_role,
        tension=tension,
        **kwargs,
    )


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------


class TestConstants:
    """Tests for module-level constants."""

    def test_formalisms_key(self) -> None:
        """FORMALISMS_KEY is the frontmatter key used for storage."""
        assert FORMALISMS_KEY == "formalisms"

    def test_formalism_headings(self) -> None:
        """FORMALISM_HEADINGS covers the three canonical heading variants."""
        assert "The Formalism" in FORMALISM_HEADINGS
        assert "Formalisms" in FORMALISM_HEADINGS
        assert "Formalism" in FORMALISM_HEADINGS

    def test_known_fields(self) -> None:
        """KNOWN_FIELDS contains all six canonical formalism field names."""
        assert "name" in KNOWN_FIELDS
        assert "expression" in KNOWN_FIELDS
        assert "operational_role" in KNOWN_FIELDS
        assert "tension" in KNOWN_FIELDS
        assert "variables" in KNOWN_FIELDS
        assert "source" in KNOWN_FIELDS
        assert "ct_structure" in KNOWN_FIELDS


# ---------------------------------------------------------------------------
# FormalismEntry
# ---------------------------------------------------------------------------


class TestFormalismEntryFromDict:
    """Tests for FormalismEntry.from_dict()."""

    def test_from_dict_all_known_fields(self) -> None:
        """from_dict() maps all known fields to typed attributes."""
        data = {
            "name": "H-Theorem",
            "expression": "dH/dt ≤ 0",
            "operational_role": "H decreases.",
            "tension": "Stosszahlansatz required.",
            "variables": ["H: H-function", "t: time"],
            "source": "Boltzmann (1872)",
            "ct_structure": "Forgetful Functor",
        }

        entry = FormalismEntry.from_dict(data)

        assert entry.name == "H-Theorem"
        assert entry.expression == "dH/dt ≤ 0"
        assert entry.operational_role == "H decreases."
        assert entry.tension == "Stosszahlansatz required."
        assert entry.variables == ["H: H-function", "t: time"]
        assert entry.source == "Boltzmann (1872)"
        assert entry.ct_structure == "Forgetful Functor"

    def test_from_dict_unknown_fields_go_to_extra(self) -> None:
        """Unknown fields are preserved in extra_fields under open-world assumption."""
        data = {
            "name": "Test",
            "expression": "f(x)",
            "operational_role": "Works.",
            "tension": "Fails.",
            "my_custom_key": "custom_value",
        }

        entry = FormalismEntry.from_dict(data)

        assert entry.extra_fields["my_custom_key"] == "custom_value"

    def test_from_dict_string_variables_coerced_to_list(self) -> None:
        """A bare string variables value is wrapped in a list."""
        data = {
            "name": "Test",
            "expression": "f(x)",
            "operational_role": "Works.",
            "tension": "Fails.",
            "variables": "x: input",
        }

        entry = FormalismEntry.from_dict(data)

        assert entry.variables == ["x: input"]

    def test_from_dict_missing_optional_fields_default_empty(self) -> None:
        """Optional fields default to empty when absent from the dict."""
        data = {
            "name": "Minimal",
            "expression": "f(x)",
            "operational_role": "Works.",
            "tension": "Fails.",
        }

        entry = FormalismEntry.from_dict(data)

        assert entry.variables == []
        assert entry.source == ""
        assert entry.ct_structure == ""
        assert entry.extra_fields == {}


class TestFormalismEntryIsValid:
    """Tests for FormalismEntry.is_valid()."""

    def test_valid_with_all_required_fields(self) -> None:
        """An entry with name, expression, operational_role, tension is valid."""
        assert _entry().is_valid() is True

    def test_invalid_empty_name(self) -> None:
        """An entry with an empty name is invalid."""
        assert _entry(name="").is_valid() is False

    def test_invalid_empty_expression(self) -> None:
        """An entry with an empty expression is invalid."""
        assert _entry(expression="").is_valid() is False

    def test_invalid_empty_operational_role(self) -> None:
        """An entry with an empty operational_role is invalid."""
        assert _entry(operational_role="").is_valid() is False

    def test_invalid_empty_tension(self) -> None:
        """An entry with an empty tension is invalid."""
        assert _entry(tension="").is_valid() is False

    def test_invalid_whitespace_only_tension(self) -> None:
        """Whitespace-only tension fails is_valid()."""
        assert _entry(tension="   ").is_valid() is False


class TestFormalismEntryToDict:
    """Tests for FormalismEntry.to_dict()."""

    def test_to_dict_includes_required_fields(self) -> None:
        """to_dict() always includes the four required fields."""
        entry = _entry()
        d = entry.to_dict()

        assert "name" in d
        assert "expression" in d
        assert "operational_role" in d
        assert "tension" in d

    def test_to_dict_omits_empty_optional_fields(self) -> None:
        """to_dict() omits source and ct_structure when empty."""
        entry = _entry()
        d = entry.to_dict()

        assert "variables" not in d
        assert "source" not in d
        assert "ct_structure" not in d

    def test_to_dict_includes_populated_optional_fields(self) -> None:
        """to_dict() includes optional fields when they have content."""
        entry = _entry(
            variables=["H: H-function"],
            source="Boltzmann (1872)",
            ct_structure="Forgetful Functor",
        )
        d = entry.to_dict()

        assert d["variables"] == ["H: H-function"]
        assert d["source"] == "Boltzmann (1872)"
        assert d["ct_structure"] == "Forgetful Functor"

    def test_to_dict_merges_extra_fields(self) -> None:
        """to_dict() merges extra_fields at the top level."""
        entry = FormalismEntry(
            name="Test",
            expression="f(x)",
            operational_role="Works.",
            tension="Fails.",
            extra_fields={"custom": "value"},
        )
        d = entry.to_dict()

        assert d["custom"] == "value"

    def test_roundtrip_from_dict_to_dict(self) -> None:
        """from_dict(entry.to_dict()) recovers the original entry."""
        original = _entry(
            variables=["H: H-function"],
            source="Boltzmann (1872)",
            ct_structure="Forgetful Functor",
        )
        recovered = FormalismEntry.from_dict(original.to_dict())

        assert recovered.name == original.name
        assert recovered.expression == original.expression
        assert recovered.operational_role == original.operational_role
        assert recovered.tension == original.tension
        assert recovered.variables == original.variables
        assert recovered.source == original.source
        assert recovered.ct_structure == original.ct_structure


# ---------------------------------------------------------------------------
# FormalismResult
# ---------------------------------------------------------------------------


class TestFormalismResult:
    """Tests for FormalismResult.has_content() and to_dict()."""

    def test_has_content_with_valid_entry(self) -> None:
        """has_content() is True when at least one valid entry exists."""
        result = FormalismResult(source_uri="phys/test", entries=[_entry()])

        assert result.has_content() is True

    def test_has_content_empty_entries(self) -> None:
        """has_content() is False for an empty entries list."""
        assert (
            FormalismResult(source_uri="phys/test", entries=[]).has_content() is False
        )

    def test_has_content_only_invalid_entries(self) -> None:
        """has_content() is False when all entries are invalid."""
        invalid = _entry(expression="")
        result = FormalismResult(source_uri="phys/test", entries=[invalid])

        assert result.has_content() is False

    def test_to_dict_source_uri(self) -> None:
        """to_dict() preserves the source_uri."""
        result = FormalismResult(source_uri="phys/boltzmann-ludwig", entries=[])

        assert result.to_dict()["source_uri"] == "phys/boltzmann-ludwig"

    def test_to_dict_excludes_invalid_entries(self) -> None:
        """to_dict() only serialises valid entries."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(name="Valid"), _entry(name="Invalid", expression="")],
        )
        d = result.to_dict()

        assert len(d["entries"]) == 1
        assert d["entries"][0]["name"] == "Valid"


# ---------------------------------------------------------------------------
# FormalismReader
# ---------------------------------------------------------------------------


class TestFormalismReader:
    """Tests for FormalismReader.read()."""

    def test_returns_none_when_formalisms_key_absent(self, tmp_path: Path) -> None:
        """read() returns None when the document has no formalisms: key."""
        path = _make_doc(tmp_path)

        result = FormalismReader().read(path)

        assert result is None

    def test_returns_result_when_formalisms_key_present(self, tmp_path: Path) -> None:
        """read() returns a FormalismResult when formalisms: key is present."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: H-Theorem\n"
                "    expression: dH/dt ≤ 0\n"
                "    operational_role: H decreases.\n"
                "    tension: Requires Stosszahlansatz.\n"
            ),
        )

        result = FormalismReader().read(path)

        assert result is not None
        assert result.has_content() is True

    def test_reads_source_uri_from_frontmatter(self, tmp_path: Path) -> None:
        """read() sets source_uri from the document's uri field."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: Test\n"
                "    expression: f(x)\n"
                "    operational_role: Works.\n"
                "    tension: Fails.\n"
            ),
        )

        result = FormalismReader().read(path)

        assert result is not None
        assert result.source_uri == "phys/test-doc"

    def test_reads_all_required_fields(self, tmp_path: Path) -> None:
        """read() maps YAML fields to FormalismEntry attributes."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: Shannon Entropy\n"
                '    expression: "H = -sum p log p"\n'
                "    operational_role: Measures statistical surprise.\n"
                "    tension: Expels semantics for consistency.\n"
                "    source: Shannon (1948)\n"
                "    ct_structure: Faithful not Full Functor\n"
            ),
        )

        result = FormalismReader().read(path)

        assert result is not None
        entry = result.entries[0]
        assert entry.name == "Shannon Entropy"
        assert entry.expression == "H = -sum p log p"
        assert entry.operational_role == "Measures statistical surprise."
        assert entry.tension == "Expels semantics for consistency."
        assert entry.source == "Shannon (1948)"
        assert entry.ct_structure == "Faithful not Full Functor"

    def test_reads_multiple_entries_in_order(self, tmp_path: Path) -> None:
        """read() preserves document order of multiple entries."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: First\n"
                "    expression: f(x)\n"
                "    operational_role: First role.\n"
                "    tension: First tension.\n"
                "  - name: Second\n"
                "    expression: g(x)\n"
                "    operational_role: Second role.\n"
                "    tension: Second tension.\n"
            ),
        )

        result = FormalismReader().read(path)

        assert result is not None
        assert len(result.entries) == 2
        assert result.entries[0].name == "First"
        assert result.entries[1].name == "Second"

    def test_reads_variables_as_list(self, tmp_path: Path) -> None:
        """read() parses the variables YAML sequence into a list of strings."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: Test\n"
                "    expression: H = -sum p log p\n"
                "    operational_role: Measures surprise.\n"
                "    tension: Expels semantics.\n"
                "    variables:\n"
                '      - "H: entropy"\n'
                '      - "p(x): probability of x"\n'
            ),
        )

        result = FormalismReader().read(path)

        assert result is not None
        assert result.entries[0].variables == ["H: entropy", "p(x): probability of x"]

    def test_empty_formalisms_list(self, tmp_path: Path) -> None:
        """read() returns an empty FormalismResult for an empty formalisms: list."""
        path = _make_doc(tmp_path, frontmatter_extra="formalisms: []\n")

        result = FormalismReader().read(path)

        assert result is not None
        assert result.entries == []
        assert result.has_content() is False


# ---------------------------------------------------------------------------
# FormalismWriter
# ---------------------------------------------------------------------------


class TestFormalismWriter:
    """Tests for FormalismWriter.write() and add_entry()."""

    def test_write_creates_formalisms_key(self, tmp_path: Path) -> None:
        """write() creates the formalisms: key when it was absent."""
        path = _make_doc(tmp_path)
        result = FormalismResult(source_uri="phys/test-doc", entries=[_entry()])

        FormalismWriter().write(path, result)

        read_back = FormalismReader().read(path)
        assert read_back is not None
        assert read_back.has_content() is True

    def test_write_preserves_existing_frontmatter(self, tmp_path: Path) -> None:
        """write() preserves all existing frontmatter fields."""
        path = _make_doc(tmp_path, frontmatter_extra="author: edphos\n")
        result = FormalismResult(source_uri="phys/test-doc", entries=[_entry()])

        FormalismWriter().write(path, result)

        content = path.read_text(encoding="utf-8")
        assert "author: edphos" in content

    def test_write_replaces_existing_formalisms(self, tmp_path: Path) -> None:
        """write() replaces an existing formalisms: key entirely."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: Old\n"
                "    expression: old(x)\n"
                "    operational_role: Old role.\n"
                "    tension: Old tension.\n"
            ),
        )
        new_result = FormalismResult(
            source_uri="phys/test-doc",
            entries=[_entry(name="New", expression="new(x)")],
        )

        FormalismWriter().write(path, new_result)

        read_back = FormalismReader().read(path)
        assert read_back is not None
        assert len(read_back.entries) == 1
        assert read_back.entries[0].name == "New"

    def test_write_skips_invalid_entries(self, tmp_path: Path) -> None:
        """write() only persists valid entries."""
        path = _make_doc(tmp_path)
        result = FormalismResult(
            source_uri="phys/test-doc",
            entries=[_entry(name="Valid"), _entry(name="Invalid", expression="")],
        )

        FormalismWriter().write(path, result)

        read_back = FormalismReader().read(path)
        assert read_back is not None
        assert len(read_back.entries) == 1
        assert read_back.entries[0].name == "Valid"

    def test_add_entry_appends_to_existing(self, tmp_path: Path) -> None:
        """add_entry() appends to an existing formalisms: list."""
        path = _make_doc(
            tmp_path,
            frontmatter_extra=(
                "formalisms:\n"
                "  - name: First\n"
                "    expression: f(x)\n"
                "    operational_role: First role.\n"
                "    tension: First tension.\n"
            ),
        )

        FormalismWriter().add_entry(path, _entry(name="Second", expression="g(x)"))

        read_back = FormalismReader().read(path)
        assert read_back is not None
        assert len(read_back.entries) == 2
        assert read_back.entries[1].name == "Second"

    def test_add_entry_creates_key_when_absent(self, tmp_path: Path) -> None:
        """add_entry() creates the formalisms: key when the document has none."""
        path = _make_doc(tmp_path)

        FormalismWriter().add_entry(path, _entry())

        read_back = FormalismReader().read(path)
        assert read_back is not None
        assert read_back.has_content() is True

    def test_add_entry_raises_for_invalid_entry(self, tmp_path: Path) -> None:
        """add_entry() raises ValueError for an invalid entry."""
        path = _make_doc(tmp_path)
        invalid = _entry(expression="")

        with pytest.raises(ValueError, match="not valid"):
            FormalismWriter().add_entry(path, invalid)


# ---------------------------------------------------------------------------
# FormalismRenderer
# ---------------------------------------------------------------------------


class TestFormalismRenderer:
    """Tests for FormalismRenderer.render() and render_entry()."""

    def test_render_empty_result_returns_empty_string(self) -> None:
        """render() returns empty string for a result with no valid entries."""
        result = FormalismResult(source_uri="phys/test", entries=[])

        assert FormalismRenderer().render(result) == ""

    def test_render_single_entry_uses_singular_heading(self) -> None:
        """render() uses '## The Formalism' heading for a single entry."""
        result = FormalismResult(source_uri="phys/test", entries=[_entry()])

        rendered = FormalismRenderer().render(result)

        assert rendered.startswith("## The Formalism")

    def test_render_multiple_entries_uses_plural_heading(self) -> None:
        """render() uses '## Formalisms' heading for multiple entries."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(name="First"), _entry(name="Second", expression="g(x)")],
        )

        rendered = FormalismRenderer().render(result)

        assert rendered.startswith("## Formalisms")

    def test_render_includes_entry_name_as_h3(self) -> None:
        """render() renders each entry name as a ### subheading."""
        result = FormalismResult(
            source_uri="phys/test", entries=[_entry(name="H-Theorem")]
        )

        rendered = FormalismRenderer().render(result)

        assert "### H-Theorem" in rendered

    def test_render_includes_expression_in_backticks(self) -> None:
        """render() wraps the expression in backticks."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(expression="dH/dt ≤ 0")],
        )

        rendered = FormalismRenderer().render(result)

        assert "`dH/dt ≤ 0`" in rendered

    def test_render_includes_variables_as_list(self) -> None:
        """render() renders variables as a bullet list under the Variables label."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(variables=["H: H-function", "t: time"])],
        )

        rendered = FormalismRenderer().render(result)

        assert "- H: H-function" in rendered
        assert "- t: time" in rendered

    def test_render_omits_variables_section_when_empty(self) -> None:
        """render() does not emit a Variables section when the list is empty."""
        result = FormalismResult(source_uri="phys/test", entries=[_entry()])

        rendered = FormalismRenderer().render(result)

        assert "**Variables:**" not in rendered

    def test_render_includes_optional_source(self) -> None:
        """render() includes Source when populated."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(source="Boltzmann (1872)")],
        )

        rendered = FormalismRenderer().render(result)

        assert "**Source:** Boltzmann (1872)" in rendered

    def test_render_omits_source_when_empty(self) -> None:
        """render() omits Source when not set."""
        result = FormalismResult(source_uri="phys/test", entries=[_entry()])

        rendered = FormalismRenderer().render(result)

        assert "**Source:**" not in rendered

    def test_render_includes_ct_structure(self) -> None:
        """render() includes CT Structure when populated."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(ct_structure="Forgetful Functor")],
        )

        rendered = FormalismRenderer().render(result)

        assert "**CT Structure:** Forgetful Functor" in rendered

    def test_render_skips_invalid_entries(self) -> None:
        """render() skips entries that fail is_valid()."""
        result = FormalismResult(
            source_uri="phys/test",
            entries=[_entry(name="Valid"), _entry(name="Invalid", expression="")],
        )

        rendered = FormalismRenderer().render(result)

        assert "### Valid" in rendered
        assert "### Invalid" not in rendered

    def test_render_entry_produces_h3_subsection(self) -> None:
        """render_entry() produces a ### subsection without a ## section heading."""
        entry = _entry(name="H-Theorem")

        rendered = FormalismRenderer().render_entry(entry)

        assert rendered.startswith("### H-Theorem")
        # No standalone ## heading (lines starting with exactly "## ", not "### ")
        lines = rendered.splitlines()
        assert not any(
            line.startswith("## ") and not line.startswith("### ") for line in lines
        )

    def test_render_entry_invalid_returns_empty(self) -> None:
        """render_entry() returns empty string for an invalid entry."""
        invalid = _entry(expression="")

        assert FormalismRenderer().render_entry(invalid) == ""

    def test_reader_writer_renderer_roundtrip(self, tmp_path: Path) -> None:
        """Reader + Writer + Renderer produce a consistent roundtrip.

        Write entries to frontmatter, read them back, render the body section.
        The rendered section must include the entry name and expression.
        """
        path = _make_doc(tmp_path)
        original = _entry(
            name="H-Theorem",
            expression="dH/dt ≤ 0",
            variables=["H: H-function"],
            source="Boltzmann (1872)",
            ct_structure="Forgetful Functor",
        )
        FormalismWriter().write(
            path, FormalismResult(source_uri="phys/test-doc", entries=[original])
        )

        read_back = FormalismReader().read(path)
        assert read_back is not None

        rendered = FormalismRenderer().render(read_back)
        assert "### H-Theorem" in rendered
        assert "`dH/dt ≤ 0`" in rendered
        assert "**Source:** Boltzmann (1872)" in rendered


# ---------------------------------------------------------------------------
# Schema registration
# ---------------------------------------------------------------------------


class TestFormalismSchema:
    """Tests for wiki/formalism schema registration in core_registry()."""

    def test_schema_is_registered(self) -> None:
        """wiki/formalism is registered in the core registry."""
        assert core_registry().get("wiki/formalism") is not None

    def test_schema_namespace(self) -> None:
        """Schema namespace is 'wiki'."""
        schema = core_registry().get("wiki/formalism")
        assert schema is not None
        assert schema.namespace == "wiki"

    def test_required_attrs(self) -> None:
        """name, expression, operational_role, tension are required."""
        schema = core_registry().get("wiki/formalism")
        assert schema is not None
        for attr in ("name", "expression", "operational_role", "tension"):
            assert schema.attrs[attr].required is True

    def test_optional_attrs(self) -> None:
        """variables, source, ct_structure are optional."""
        schema = core_registry().get("wiki/formalism")
        assert schema is not None
        for attr in ("variables", "source", "ct_structure"):
            assert schema.attrs[attr].required is False

    def test_example_passes_validation(self) -> None:
        """The schema's built-in example passes validate_block()."""
        schema = core_registry().get("wiki/formalism")
        assert schema is not None
        example_block = schema.generate_example()
        errors = schema.validate_block(example_block)
        assert errors == [], f"Example failed validation: {errors}"

    def test_posture_is_conventional(self) -> None:
        """wiki/formalism has Conventional (C) posture."""
        schema = core_registry().get("wiki/formalism")
        assert schema is not None
        assert schema.posture == "C"
