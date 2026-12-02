"""Unit tests for the Axiomatic JSON utility.

Follows the 'Design by Testability' axiom, verifying that the JSON processor
correctly handles Pydantic models, NumPy arrays, and ISO datetimes while
maintaining operational mode integrity.
"""

from __future__ import annotations

import json
import uuid

import numpy as np
import pytest

from phosphene.mdrag import json as axiomatic_json


def test_basic_serialization():
    """Verify that basic types are correctly serialised."""
    data = {"a": 1, "b": "text", "c": [True, False, None]}
    result = axiomatic_json.dumps(data)
    # Use standard json to verify content (agnostic of implementation)
    parsed = json.loads(result)
    assert parsed == data


def test_pydantic_serialization(sample_pydantic_model):
    """Verify that Pydantic models are correctly serialised."""
    result = axiomatic_json.dumps(sample_pydantic_model)
    parsed = json.loads(result)
    assert parsed["name"] == "test"
    assert parsed["value"] == 42
    assert parsed["tags"] == ["tag1", "tag2"]


def test_complex_type_serialization(complex_data):
    """Verify that NumPy, Datetime, and UUID are correctly handled."""
    result = axiomatic_json.dumps(complex_data)
    parsed = json.loads(result)

    assert parsed["timestamp"].startswith("2026-04-28T12:00:00")
    assert isinstance(uuid.UUID(parsed["id"]), uuid.UUID)
    assert parsed["vector"] == [1.0, 2.0, 3.0]
    assert parsed["nested"]["key"] == "value"


def test_pretty_printing():
    """Verify that the pretty=True flag produces indented output."""
    data = {"a": 1, "b": 2}
    result = axiomatic_json.dumps(data, pretty=True)
    assert "\n" in result
    assert "  " in result  # Check for 2-space indentation


def test_deserialization():
    """Verify that JSON strings are correctly parsed back to Python objects."""
    doc = '{"uri": "test/v1", "score": 95}'
    parsed = axiomatic_json.loads(doc)
    assert parsed["uri"] == "test/v1"
    assert parsed["score"] == 95


@pytest.mark.parametrize(
    "invalid_json",
    [
        "{invalid}",
        "['unclosed'",
    ],
)
def test_deserialization_errors(invalid_json):
    """Verify that malformed JSON raises appropriate errors."""
    with pytest.raises(Exception):  # orjson raises orjson.JSONDecodeError
        axiomatic_json.loads(invalid_json)


def test_numpy_roundtrip():
    """Verify that NumPy arrays can be serialised and parsed back as lists."""
    vec = np.array([0.1, 0.2], dtype=np.float32)
    result = axiomatic_json.dumps({"vec": vec})
    parsed = axiomatic_json.loads(result)
    assert parsed["vec"] == [pytest.approx(0.1), pytest.approx(0.2)]


def test_list_of_pydantic_models(sample_pydantic_model):
    """Verify that a list of Pydantic models is correctly serialised."""
    data = [sample_pydantic_model, sample_pydantic_model]
    result = axiomatic_json.dumps(data)
    parsed = json.loads(result)
    assert isinstance(parsed, list)
    assert len(parsed) == 2
    assert parsed[0]["name"] == "test"


def test_unsupported_type():
    """Verify that an unsupported type raises a TypeError via the fallback encoder."""

    class Unsupported:
        pass

    with pytest.raises(TypeError, match="is not JSON serializable"):
        axiomatic_json.dumps({"u": Unsupported()})
