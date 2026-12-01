"""Core InvariantStatic base model for phosphene.stanza."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class InvariantStatic(BaseModel):
    """Immutable data model under the Open-World Assumption (OWA).

    Enforces frozen state while allowing arbitrary open-world attribute accretion
    without closed-world schema rejection.
    """

    model_config = ConfigDict(
        frozen=True,
        extra="allow",
        str_strip_whitespace=True,
    )
