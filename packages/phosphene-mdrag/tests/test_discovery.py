"""Tests for phosphene.mdrag.discovery."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from phosphene.mdrag.discovery import (
    DiscoveryEngine,
    DocumentInterface,
    DocumentRegistry,
)


@pytest.fixture()
def mock_registry(tmp_path: Path) -> Path:
    """Creates a tiered mock registry structure.

    - meta/WORKSPACE_REGISTRY.md (Stage 1)
    - meta/namespaces/biol.md (Stage 2)
    - meta/namespaces/ops.md (Stage 2)
    - meta/namespaces/articles.md (Stage 2)
    """
    meta_dir = tmp_path / "meta"
    ns_dir = meta_dir / "namespaces"
    meta_dir.mkdir(parents=True)
    ns_dir.mkdir()

    registry_path = meta_dir / "WORKSPACE_REGISTRY.md"

    # Stage 1 Index
    stage1_fm = {
        "uri": "ops/workspace-registry",
        "namespaces": {
            "biol": {"registry": "meta/namespaces/biol.md", "count": 1},
            "ops": {"registry": "meta/namespaces/ops.md", "count": 1},
            "articles": {"registry": "meta/namespaces/articles.md", "count": 1},
        },
    }
    registry_path.write_text("---\n" + yaml.dump(stage1_fm) + "---\n", encoding="utf-8")

    # Stage 2 Registries
    biol_fm = {
        "uri": "ops/namespace-registry/biol",
        "registry": {
            "biol/sapolsky": {
                "path": "research/bio.md",
                "summary": "Notes on stress.",
                "relevant_when": ["context:bio", "research-mode"],
                "sections": {"stress": "Stress"},
            }
        },
    }
    (ns_dir / "biol.md").write_text(
        "---\n" + yaml.dump(biol_fm) + "---\n", encoding="utf-8"
    )

    ops_fm = {
        "uri": "ops/namespace-registry/ops",
        "registry": {
            "ops/team/okrs": {
                "path": "ops/okrs.md",
                "summary": "Quarterly goals.",
                "relevant_when": ["admin"],
                "sections": {"q1": "Q1"},
            }
        },
    }
    (ns_dir / "ops.md").write_text(
        "---\n" + yaml.dump(ops_fm) + "---\n", encoding="utf-8"
    )

    art_fm = {
        "uri": "ops/namespace-registry/articles",
        "registry": {
            "articles/start-hardware": {
                "path": "articles/hardware.md",
                "summary": "Building things.",
                "relevant_when": ["hardware", "tutorial"],
                "sections": {},
            }
        },
    }
    (ns_dir / "articles.md").write_text(
        "---\n" + yaml.dump(art_fm) + "---\n", encoding="utf-8"
    )

    return registry_path


class TestDiscoveryEngine:
    def test_load_registry_extracts_data(self, mock_registry: Path) -> None:
        engine = DiscoveryEngine(mock_registry)
        engine.load_registry()
        assert "biol/sapolsky" in engine._registry
        assert engine._registry["biol/sapolsky"]["summary"] == "Notes on stress."

    def test_query_by_namespace(self, mock_registry: Path) -> None:
        engine = DiscoveryEngine(mock_registry)
        results = engine.query(ns="biol")
        assert len(results) == 1
        assert results[0].uri == "biol/sapolsky"

    def test_query_by_relevant_when(self, mock_registry: Path) -> None:
        engine = DiscoveryEngine(mock_registry)
        results = engine.query(relevant_when="hardware")
        assert len(results) == 1
        assert results[0].uri == "articles/start-hardware"

    def test_query_by_multiple_tags(self, mock_registry: Path) -> None:
        engine = DiscoveryEngine(mock_registry)
        results = engine.query(relevant_when=["admin", "tutorial"])
        # Should match anything with EITHER tag
        assert len(results) == 2
        assert {r.uri for r in results} == {"ops/team/okrs", "articles/start-hardware"}

    def test_get_interface_returns_record(self, mock_registry: Path) -> None:
        engine = DiscoveryEngine(mock_registry)
        interface = engine.get_interface("biol/sapolsky")
        assert interface is not None
        assert isinstance(interface, DocumentInterface)
        assert interface.uri == "biol/sapolsky"
        assert interface.summary == "Notes on stress."
        assert "stress" in interface.sections

    def test_get_interface_returns_none_if_missing(self, mock_registry: Path) -> None:
        engine = DiscoveryEngine(mock_registry)
        assert engine.get_interface("missing/uri") is None


class MockDocumentRegistry:
    """Mock registry storing datasets in memory to decouple from physical files."""

    def __init__(
        self, index_data: dict[str, Any], namespace_data: dict[str, dict[str, Any]]
    ) -> None:
        self.index_data = index_data
        self.namespace_data = namespace_data

    def read_index(self, registry_path: Path) -> dict[str, Any]:
        return self.index_data

    def read_namespace(self, registry_path: Path, relative_path: str) -> dict[str, Any]:
        return self.namespace_data.get(relative_path, {})


class TestDecoupledDocumentRegistry:
    def test_mock_registry_conforms_to_protocol(self) -> None:
        index_data: dict[str, Any] = {}
        namespace_data: dict[str, dict[str, Any]] = {}
        mock_reg = MockDocumentRegistry(index_data, namespace_data)
        assert isinstance(mock_reg, DocumentRegistry)

    def test_mock_registry_discovery(self) -> None:
        index_data = {
            "namespaces": {
                "neuro": {"registry": "meta/namespaces/neuro.md"},
                "ai": {"registry": "meta/namespaces/ai.md"},
            }
        }
        namespace_data = {
            "meta/namespaces/neuro.md": {
                "registry": {
                    "neuro/olfaction": {
                        "path": "neuroscience/olfaction.md",
                        "summary": "Olfactory bulb coding.",
                        "relevant_when": ["biology", "sensory"],
                    }
                }
            },
            "meta/namespaces/ai.md": {
                "registry": {
                    "ai/transformers": {
                        "path": "ai/transformers.md",
                        "summary": "Attention is all you need.",
                        "relevant_when": ["technology", "nlp"],
                    }
                }
            },
        }

        mock_reg = MockDocumentRegistry(index_data, namespace_data)
        engine = DiscoveryEngine(
            registry_path=Path("dummy_stage1.md"), registry=mock_reg
        )
        engine.load_registry()

        # Check loaded data
        assert "neuro/olfaction" in engine._registry
        assert "ai/transformers" in engine._registry

        # Query tests
        results = engine.query(ns="neuro")
        assert len(results) == 1
        assert results[0].uri == "neuro/olfaction"
        assert results[0].path == "neuroscience/olfaction.md"

        results_tag = engine.query(relevant_when="nlp")
        assert len(results_tag) == 1
        assert results_tag[0].uri == "ai/transformers"

    def test_mock_registry_get_interface(self) -> None:
        index_data = {
            "namespaces": {
                "neuro": {"registry": "meta/namespaces/neuro.md"},
            }
        }
        namespace_data = {
            "meta/namespaces/neuro.md": {
                "registry": {
                    "neuro/olfaction": {
                        "path": "neuroscience/olfaction.md",
                        "summary": "Olfactory bulb coding.",
                        "relevant_when": ["biology", "sensory"],
                    }
                }
            }
        }

        mock_reg = MockDocumentRegistry(index_data, namespace_data)
        engine = DiscoveryEngine(
            registry_path=Path("dummy_stage1.md"), registry=mock_reg
        )

        # Test lazy load via get_interface
        interface = engine.get_interface("neuro/olfaction")
        assert interface is not None
        assert interface.uri == "neuro/olfaction"
        assert interface.summary == "Olfactory bulb coding."
