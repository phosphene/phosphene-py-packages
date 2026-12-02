"""phosphene.mdrag package root."""

from __future__ import annotations

__version__ = "0.2.0"

from phosphene.mdrag.discovery import (
    DiscoveryEngine,
    DocumentInterface,
    DocumentRegistry,
    FilesystemDocumentRegistry,
)

__all__ = [
    "DiscoveryEngine",
    "DocumentInterface",
    "DocumentRegistry",
    "FilesystemDocumentRegistry",
]
