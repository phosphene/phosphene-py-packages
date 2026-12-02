"""phosphene.stanza — Sovereign semiotic and epistemic workbench."""

__version__ = "0.2.0"

from phosphene.stanza.zipper import (
    Path,
    TreeZipper,
    find_coordinate_zipper,
    find_node_zipper,
    query_all_nodes,
    replace_ast_subtree,
    replace_node,
    update_ast_subtree,
    update_node,
)
from phosphene.stanza.witness import (
    NormalizationRule,
    WitnessLocation,
    WitnessVerdict,
    exact_contiguous,
    is_boundary_arbitrary,
    is_verbatim_register,
    locate,
    normalize,
    verify_witness,
    verify_witnesses,
)
from phosphene.stanza.refinement import (
    SectionSpec,
    apply_refinement_patch,
    apply_section_patch,
    find_section_zipper,
    patch_coordinate_subtree,
    patch_section_subtree,
    update_section_body,
)

__all__ = [
    "Path",
    "TreeZipper",
    "find_coordinate_zipper",
    "find_node_zipper",
    "query_all_nodes",
    "replace_ast_subtree",
    "replace_node",
    "update_ast_subtree",
    "update_node",
    "NormalizationRule",
    "WitnessLocation",
    "WitnessVerdict",
    "exact_contiguous",
    "is_boundary_arbitrary",
    "is_verbatim_register",
    "locate",
    "normalize",
    "verify_witness",
    "verify_witnesses",
    "SectionSpec",
    "apply_refinement_patch",
    "apply_section_patch",
    "find_section_zipper",
    "patch_coordinate_subtree",
    "patch_section_subtree",
    "update_section_body",
]
