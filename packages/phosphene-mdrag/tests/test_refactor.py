"""Tests for RefactorTransformer — namespace migration and link slugification."""

from __future__ import annotations

from phosphene.mdrag.refactor import RefactorTransformer


def test_refactor_namespace_and_links(mdrag_engine):
    """RefactorTransformer remaps legacy namespaces and slugifies WikiLinks."""
    legacy_content = """---
uri: bio/michael-levin-v1
id: bio/michael-levin
namespace: bio
related:
  - "[[origins/Valence-Ingress Framework]]"
---
# Michael Levin
See [[bio/Cervera Levin Mafe 2026]] for details.
"""
    filepath = "research-wiki/wiki/sci.bio/michael-levin.md"
    ast = mdrag_engine.read(legacy_content)

    transformer = RefactorTransformer(filepath)
    new_ast = transformer.transform(ast)

    assert new_ast.metadata.ns == "sci.bio"
    assert new_ast.metadata.id == "sci.bio/michael-levin"
    assert not hasattr(new_ast.metadata, "namespace")
    assert new_ast.metadata.related == ["[[sci.origins/valence-ingress-framework]]"]

    body_p = next(
        b
        for b in new_ast.blocks
        if b.type == "paragraph" and "cervera" in b.attrs["content"]
    )
    assert "[[sci.bio/cervera-levin-mafe-2026]]" in body_p.attrs["content"]


def test_refactor_slugification():
    """RefactorTransformer._fix_links slugifies and remaps namespace prefixes correctly."""
    transformer = RefactorTransformer("any/path.md")

    assert (
        transformer._fix_links("[[origins/Pre-IE Mediterranean Network]]")
        == "[[sci.origins/pre-ie-mediterranean-network]]"
    )
    assert transformer._fix_links("{bio/Gap Junctions}") == "{sci.bio/gap-junctions}"
    assert transformer._fix_links("No change here.") == "No change here."
    assert transformer._fix_links("[[people/Sapolsky]]") == "[[people/sapolsky]]"
