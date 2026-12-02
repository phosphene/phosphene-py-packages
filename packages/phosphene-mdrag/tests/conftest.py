"""Shared fixtures for the mdrag test suite.

Fixtures here are available to all test modules under mdrag/tests/.
Extractor-level fixtures (registry, full_registry) are defined here so
they can be shared as the extractor system grows across multiple test modules.
"""

from __future__ import annotations

import pytest

from phosphene.mdrag.block_rules import ExtractorRegistry, default_registry


@pytest.fixture()
def registry() -> ExtractorRegistry:
    """A fresh empty ExtractorRegistry for each test."""
    return ExtractorRegistry()


@pytest.fixture()
def full_registry() -> ExtractorRegistry:
    """The default fully-configured registry via default_registry()."""
    return default_registry()


@pytest.fixture()
def sample_pydantic_model():
    """A sample InvariantDynamic model for testing."""
    from phosphene.mdrag.core import InvariantDynamic

    class SampleModel(InvariantDynamic):
        name: str
        value: int
        tags: list[str] = []

    return SampleModel(name="test", value=42, tags=["tag1", "tag2"])


@pytest.fixture()
def complex_data():
    """A dictionary containing types that usually require special handling."""
    import datetime
    import uuid

    import numpy as np

    return {
        "timestamp": datetime.datetime(2026, 4, 28, 12, 0, 0, tzinfo=datetime.UTC),
        "id": uuid.uuid4(),
        "vector": np.array([1.0, 2.0, 3.0], dtype=np.float32),
        "nested": {"key": "value"},
    }
