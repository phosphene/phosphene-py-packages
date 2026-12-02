"""Tests for realization claim coordinate addressability validation in MarkdownEngine."""

from __future__ import annotations

from pathlib import Path

import pytest

from phosphene.mdrag.engine import MarkdownEngine


def test_validation_local_coordinate_success() -> None:
    """A realization claim passes validation if its local source exists."""
    text = """---
id: test/doc
---

# My Heading

{:realization/claim:
  source="test/doc#my-heading",
  target="phosphene.mdrag.engine.MarkdownEngine",
  realization_type="analytic",
  domain="test"
}
"""
    engine = MarkdownEngine()
    ast = engine.read(text)
    assert ast.uri == "test/doc"


def test_validation_local_coordinate_failure() -> None:
    """A realization claim fails validation if its local source does not exist."""
    text = """---
id: test/doc
---

# My Heading

{:realization/claim:
  source="test/doc#nonexistent-heading",
  target="phosphene.mdrag.engine.MarkdownEngine",
  realization_type="analytic",
  domain="test"
}
"""
    engine = MarkdownEngine()
    with pytest.raises(ValueError) as exc:
        engine.read(text)
    assert (
        "Local source coordinate 'test/doc#nonexistent-heading' is not addressable"
        in str(exc.value)
    )


def test_validation_external_coordinate_success(tmp_path: Path) -> None:
    """An external source coordinate passes validation if resolved successfully."""
    # Write the external file
    ext_file = tmp_path / "ext-doc.md"
    ext_file.write_text("""---
id: ext/doc
---

# Target Heading
""")

    # Write the source file containing the claim
    src_text = """---
id: src/doc
---

{:realization/claim:
  source="ext/doc#target-heading",
  target="phosphene.mdrag.engine.MarkdownEngine",
  realization_type="analytic",
  domain="test"
}
"""

    # Create resolver
    def resolver(uri: str) -> Path | None:
        if uri == "ext/doc":
            return ext_file
        return None

    engine = MarkdownEngine(resolver=resolver)
    ast = engine.read(src_text)
    assert ast.uri == "src/doc"


def test_validation_external_coordinate_failure(tmp_path: Path) -> None:
    """An external source coordinate fails validation if the fragment does not exist."""
    ext_file = tmp_path / "ext-doc.md"
    ext_file.write_text("""---
id: ext/doc
---

# Other Heading
""")

    src_text = """---
id: src/doc
---

{:realization/claim:
  source="ext/doc#nonexistent-heading",
  target="phosphene.mdrag.engine.MarkdownEngine",
  realization_type="analytic",
  domain="test"
}
"""

    def resolver(uri: str) -> Path | None:
        if uri == "ext/doc":
            return ext_file
        return None

    engine = MarkdownEngine(resolver=resolver)
    with pytest.raises(ValueError) as exc:
        engine.read(src_text)
    assert (
        "External source coordinate 'ext/doc#nonexistent-heading' is not addressable"
        in str(exc.value)
    )


def test_validation_target_coordinate_success() -> None:
    """Target python coordinates are validated by attempting dynamic imports."""
    text = """---
id: test/doc
---

# My Heading

{:realization/claim:
  source="test/doc#my-heading",
  target="phosphene.mdrag.models.Block",
  realization_type="analytic",
  domain="test"
}
"""
    engine = MarkdownEngine()
    ast = engine.read(text)
    assert ast.uri == "test/doc"


def test_validation_target_coordinate_failure() -> None:
    """Invalid target python coordinates raise ValueError."""
    text = """---
id: test/doc
---

# My Heading

{:realization/claim:
  source="test/doc#my-heading",
  target="phosphene.mdrag.nonexistent.Module",
  realization_type="analytic",
  domain="test"
}
"""
    engine = MarkdownEngine()
    with pytest.raises(ValueError) as exc:
        engine.read(text)
    assert (
        "Target python coordinate 'phosphene.mdrag.nonexistent.Module' is not addressable"
        in str(exc.value)
    )
