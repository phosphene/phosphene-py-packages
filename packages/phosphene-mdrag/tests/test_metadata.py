import pytest


@pytest.mark.parametrize(
    "source, expected_uri, description",
    [
        # 1. Canonical YAML
        (
            """---
uri: sci.bio/test-v1
title: Test Doc
---
# Content""",
            "sci.bio/test-v1",
            "Canonical YAML header",
        ),
        # 2. Legacy Header (first block)
        (
            """uri: sci.bio/legacy-v1

# Content""",
            "sci.bio/legacy-v1",
            "Legacy single-line header",
        ),
        # 3. Hybrid (Mixed) - YAML should win
        (
            """---
uri: sci.bio/yaml-v1
---
uri: sci.bio/ignored-v1

# Content""",
            "sci.bio/yaml-v1",
            "Mixed (YAML takes precedence)",
        ),
        # 4. Paragraph Fallback (Not first block but first found uri:)
        (
            """# Intro
This is a doc.
uri: sci.bio/fallback-v1
# Content""",
            "sci.bio/fallback-v1",
            "Paragraph fallback (legacy)",
        ),
        # 5. Metadata extraction
        (
            """---
uri: sci.bio/meta-v1
title: My Title
status: complete
tags: [tag1, tag2]
---
# Content""",
            "sci.bio/meta-v1",
            "Full metadata extraction",
        ),
    ],
)
def test_metadata_extraction(mdrag_engine, source, expected_uri, description):
    """Verify that different document identity formats are correctly resolve to a URI."""
    ast = mdrag_engine.read(source)
    assert ast.uri == expected_uri, f"Failed: {description}"

    # If the source had YAML, verify the metadata object exists
    if "---" in source:
        assert ast.metadata is not None
        assert ast.metadata.uri == expected_uri


@pytest.mark.parametrize(
    "invalid_source, match_msg",
    [
        ("", "Missing document identity"),
        ("# Heading\nNo URI here", "Missing document identity"),
        ("---\ntitle: No URI\n---\n# Content", "Missing document identity"),
    ],
)
def test_metadata_errors(mdrag_engine, invalid_source, match_msg):
    """Verify that missing or broken identity raises appropriate errors."""
    with pytest.raises(ValueError, match=match_msg):
        mdrag_engine.read(invalid_source)


def test_pydantic_metadata_validation(mdrag_engine):
    """Verify that metadata fields map to the Pydantic Metadata model."""
    doc = """---
uri: sci.bio/sapolsky-v1
id: sci.bio/sapolsky-robert
title: Robert Sapolsky
status: draft
tags: [stress, primatology]
---
# Content"""
    ast = mdrag_engine.read(doc)
    assert ast.metadata.id == "sci.bio/sapolsky-robert"
    assert "stress" in ast.metadata.tags
    assert ast.metadata.status == "draft"


def test_hardened_metadata_fields(mdrag_engine):
    """Verify that the new hardened metadata fields (layers, direction, reasoning) are extracted."""
    doc = """---
uri: sci.bio/hardened-v1
id: sci.bio/hardened-doc
layers: [1, 2, 3]
direction: forward
reasoning:
  priority: high
  intent: validation
---
# Content"""
    ast = mdrag_engine.read(doc)
    assert ast.metadata.layers == [1, 2, 3]
    assert ast.metadata.direction == "forward"
    assert ast.metadata.reasoning["priority"] == "high"
    assert ast.metadata.reasoning["intent"] == "validation"


def test_metadata_extra_allow(mdrag_engine):
    """Verify that unknown keys are still allowed (OWA) in InvariantDynamic Metadata."""
    doc = """---
id: test/owa
unknown_key: "preserved"
---
# Content"""
    ast = mdrag_engine.read(doc)
    # Pydantic v2 extra fields are accessible via __dict__ or model_extra if configured
    # InvariantDynamic uses extra="allow"
    assert ast.metadata.unknown_key == "preserved"
