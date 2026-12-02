"""Tests for phosphene.mdrag.observations — structural characterisation lens.

Covers:
- ObservationType enum values
- _classify_epistemic_structure: observational/synthetic/derivative/absent
- _classify_convergence_breadth: focused/broad/absent
- _classify_departure_orientation: methodological/substantive/mixed/absent
- _classify_responds_to: practical/interpretive/theoretical/absent
- ObservationsLens.observe(): full integration over synthetic GenealogyResult
- DocumentObservations.has_content() and to_dict()
"""

from __future__ import annotations

from phosphene.mdrag.genealogy import GenealogyResult, MorphismTarget
from phosphene.mdrag.observations import (
    DocumentObservations,
    Observation,
    ObservationsLens,
    ObservationType,
    _classify_convergence_breadth,
    _classify_departure_orientation,
    _classify_epistemic_structure,
    _classify_responds_to,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ext(text: str) -> MorphismTarget:
    """Create an external (unresolved) MorphismTarget.

    Args:
        text: Raw bullet text.

    Returns:
        Unresolved MorphismTarget.
    """
    return MorphismTarget(raw_text=text, uri=None, resolved=False)


def _corpus(uri: str, gloss: str = "") -> MorphismTarget:
    """Create a corpus (resolved) MorphismTarget.

    Args:
        uri: Corpus URI.
        gloss: Optional gloss appended after ' — '.

    Returns:
        Resolved MorphismTarget.
    """
    raw = f"[[{uri}]]" + (f" — {gloss}" if gloss else "")
    return MorphismTarget(raw_text=raw, uri=uri, resolved=True)


def _result(
    source: str = "biol/test",
    builds_on: list[MorphismTarget] | None = None,
    converges_with: list[MorphismTarget] | None = None,
    departs_from: list[MorphismTarget] | None = None,
    responds_to: list[MorphismTarget] | None = None,
    downstream: list[MorphismTarget] | None = None,
) -> GenealogyResult:
    """Build a synthetic GenealogyResult for observation tests.

    Args:
        source: Document URI.
        builds_on: builds-on targets.
        converges_with: converges-with targets.
        departs_from: departs-from targets.
        responds_to: responds-to targets.
        downstream: downstream targets.

    Returns:
        GenealogyResult with the provided targets.
    """
    forward = {}
    if builds_on:
        forward["builds-on"] = builds_on
    if converges_with:
        forward["converges-with"] = converges_with
    if departs_from:
        forward["departs-from"] = departs_from
    if responds_to:
        forward["responds-to"] = responds_to
    return GenealogyResult(
        source_uri=source,
        forward=forward,
        downstream=downstream or [],
    )


# ---------------------------------------------------------------------------
# _classify_epistemic_structure
# ---------------------------------------------------------------------------


class TestClassifyEpistemicStructure:
    """Tests for _classify_epistemic_structure()."""

    def test_all_external_is_observational(self) -> None:
        """All-external builds-on produces observational classification."""
        targets = [_ext("Turing (1952)"), _ext("Waddington"), _ext("Abbi (2013)")]
        value, note = _classify_epistemic_structure(targets)
        assert value == "observational"
        assert "first-generation" in note

    def test_all_corpus_is_derivative(self) -> None:
        """All-corpus builds-on produces derivative classification."""
        targets = [_corpus("biol/levin"), _corpus("sci.origins/vif")]
        value, note = _classify_epistemic_structure(targets)
        assert value == "derivative"

    def test_mixed_is_synthetic(self) -> None:
        """Mixed corpus and external builds-on produces synthetic classification."""
        targets = [_corpus("biol/levin"), _ext("Turing (1952)")]
        value, note = _classify_epistemic_structure(targets)
        assert value == "synthetic"
        assert "synthesis" in note

    def test_empty_is_absent(self) -> None:
        """Empty targets list returns absent classification."""
        value, _ = _classify_epistemic_structure([])
        assert value == "absent"


# ---------------------------------------------------------------------------
# _classify_convergence_breadth
# ---------------------------------------------------------------------------


class TestClassifyConvergenceBreadth:
    """Tests for _classify_convergence_breadth()."""

    def test_single_is_focused(self) -> None:
        """Single converges-with entry produces focused classification."""
        targets = [_ext("Friston — free energy principle")]
        value, note = _classify_convergence_breadth(targets)
        assert value == "focused"
        assert "Single convergence" in note

    def test_multiple_is_broad(self) -> None:
        """Multiple converges-with entries produce broad classification."""
        targets = [_ext("Friston"), _ext("Maturana & Varela"), _ext("Kauffman")]
        value, note = _classify_convergence_breadth(targets)
        assert value == "broad"
        assert "load-bearing" in note

    def test_empty_is_absent(self) -> None:
        """Empty targets list returns absent classification."""
        value, _ = _classify_convergence_breadth([])
        assert value == "absent"

    def test_broad_includes_count(self) -> None:
        """Broad classification note includes the count of convergences."""
        targets = [_ext("A"), _ext("B"), _ext("C")]
        value, note = _classify_convergence_breadth(targets)
        assert "3" in note


# ---------------------------------------------------------------------------
# _classify_departure_orientation
# ---------------------------------------------------------------------------


class TestClassifyDepartureOrientation:
    """Tests for _classify_departure_orientation()."""

    def test_methodological_markers_detected(self) -> None:
        """Entries with methodological markers produce methodological classification."""
        targets = [
            _ext("Standard historical linguistics methodology — sound correspondence"),
            _ext("Universal grammar / innate structure arguments"),
        ]
        value, note = _classify_departure_orientation(targets)
        assert value == "methodological"
        assert "method" in note.lower()

    def test_substantive_markers_detected(self) -> None:
        """Entries with substantive markers produce substantive classification."""
        targets = [
            _ext("Gene-centric view (Dawkins) — cognition is not reducible"),
            _ext("Neo-Darwinian synthesis — rejects replication-first framing"),
        ]
        value, note = _classify_departure_orientation(targets)
        assert value == "substantive"

    def test_mixed_when_both_present(self) -> None:
        """Mixed classification when both methodological and substantive markers present."""
        targets = [
            _ext("Standard historical linguistics methodology"),
            _ext(
                "E.O. Wilson / classic sociobiology — rejects the genetic-determinist"
            ),
        ]
        value, _ = _classify_departure_orientation(targets)
        assert value == "mixed"

    def test_empty_is_absent(self) -> None:
        """Empty targets list returns absent classification."""
        value, _ = _classify_departure_orientation([])
        assert value == "absent"


# ---------------------------------------------------------------------------
# _classify_responds_to
# ---------------------------------------------------------------------------


class TestClassifyRespondsTo:
    """Tests for _classify_responds_to()."""

    def test_practical_markers_detected(self) -> None:
        """Entries with practical markers produce practical classification."""
        targets = [_ext("Resource constraints in fieldwork")]
        value, note = _classify_responds_to(targets)
        assert value == "practical"
        assert "practical" in note.lower()

    def test_interpretive_markers_detected(self) -> None:
        """Entries with interpretive markers produce interpretive classification."""
        targets = [
            _ext(
                "Public misreading of testosterone research — correcting the narrative"
            )
        ]
        value, note = _classify_responds_to(targets)
        assert value == "interpretive"

    def test_theoretical_when_no_markers(self) -> None:
        """Entries without specific markers produce theoretical classification."""
        targets = [_ext("The free will literature (philosophical)")]
        value, _ = _classify_responds_to(targets)
        assert value == "theoretical"

    def test_empty_is_absent(self) -> None:
        """Empty targets list returns absent classification."""
        value, _ = _classify_responds_to([])
        assert value == "absent"


# ---------------------------------------------------------------------------
# ObservationsLens.observe
# ---------------------------------------------------------------------------


class TestObservationsLens:
    """Tests for ObservationsLens.observe()."""

    def test_empty_result_produces_no_observations(self) -> None:
        """A GenealogyResult with no content produces empty observations."""
        result = _result()
        obs = ObservationsLens().observe(result)
        assert not obs.has_content()

    def test_builds_on_produces_epistemic_observation(self) -> None:
        """builds-on entries produce an epistemic_structure observation."""
        result = _result(builds_on=[_ext("Turing"), _ext("Waddington")])
        obs = ObservationsLens().observe(result)
        types = [o.obs_type for o in obs.observations]
        assert ObservationType.EPISTEMIC_STRUCTURE in types

    def test_converges_with_produces_convergence_observation(self) -> None:
        """converges-with entries produce a convergence_breadth observation."""
        result = _result(converges_with=[_ext("Friston"), _ext("Kauffman")])
        obs = ObservationsLens().observe(result)
        types = [o.obs_type for o in obs.observations]
        assert ObservationType.CONVERGENCE_BREADTH in types

    def test_departs_from_produces_departure_observation(self) -> None:
        """departs-from entries produce a departure_orientation observation."""
        result = _result(departs_from=[_ext("Neo-Darwinian synthesis")])
        obs = ObservationsLens().observe(result)
        types = [o.obs_type for o in obs.observations]
        assert ObservationType.DEPARTURE_ORIENTATION in types

    def test_responds_to_produces_responds_observation(self) -> None:
        """responds-to entries produce a responds_to_orientation observation."""
        result = _result(responds_to=[_ext("Resource constraints in fieldwork")])
        obs = ObservationsLens().observe(result)
        types = [o.obs_type for o in obs.observations]
        assert ObservationType.RESPONDS_TO_ORIENTATION in types

    def test_incomplete_responds_to_excluded(self) -> None:
        """Incomplete responds-to entries (bare '[') are excluded."""
        result = _result(responds_to=[MorphismTarget("[", None, False)])
        obs = ObservationsLens().observe(result)
        types = [o.obs_type for o in obs.observations]
        assert ObservationType.RESPONDS_TO_ORIENTATION not in types

    def test_source_uri_preserved(self) -> None:
        """source_uri is correctly propagated to DocumentObservations."""
        result = _result(source="biol/sapolsky-robert", builds_on=[_ext("Selye")])
        obs = ObservationsLens().observe(result)
        assert obs.source_uri == "biol/sapolsky-robert"

    def test_body_grammar_profile(self) -> None:
        """Body-grammar pattern: all-external builds-on + broad convergence + methodological departure."""
        result = _result(
            source="sci.origins/body-grammar",
            builds_on=[
                _ext("Abbi (2013)"),
                _ext("Trask (1997)"),
                _ext("Klimov (1998)"),
            ],
            converges_with=[
                _ext("Out-of-Africa coastal dispersal"),
                _ext("Pre-IE substrate"),
                _ext("Long-range typology"),
            ],
            departs_from=[
                _ext("Standard historical linguistics methodology"),
                _ext("Universal grammar"),
                _ext("Nostratic"),
            ],
        )
        obs = ObservationsLens().observe(result)
        by_type = {o.obs_type: o for o in obs.observations}

        assert by_type[ObservationType.EPISTEMIC_STRUCTURE].value == "observational"
        assert by_type[ObservationType.CONVERGENCE_BREADTH].value == "broad"
        assert by_type[ObservationType.DEPARTURE_ORIENTATION].value == "methodological"


# ---------------------------------------------------------------------------
# DocumentObservations
# ---------------------------------------------------------------------------


class TestDocumentObservations:
    """Tests for DocumentObservations utility methods."""

    def test_has_content_false_when_empty(self) -> None:
        """has_content() returns False when no observations were made."""
        doc_obs = DocumentObservations(source_uri="biol/empty")
        assert not doc_obs.has_content()

    def test_has_content_true_with_observations(self) -> None:
        """has_content() returns True when observations are present."""
        obs = Observation(
            obs_type=ObservationType.EPISTEMIC_STRUCTURE,
            value="observational",
            evidence=["Turing"],
            note="First-generation hypothesis.",
        )
        doc_obs = DocumentObservations(source_uri="biol/test", observations=[obs])
        assert doc_obs.has_content()

    def test_to_dict_structure(self) -> None:
        """to_dict() produces expected nested structure."""
        obs = Observation(
            obs_type=ObservationType.EPISTEMIC_STRUCTURE,
            value="observational",
            evidence=["Turing", "Waddington"],
            note="All external.",
        )
        doc_obs = DocumentObservations(source_uri="biol/test", observations=[obs])
        d = doc_obs.to_dict()
        assert d["source_uri"] == "biol/test"
        assert len(d["observations"]) == 1
        assert d["observations"][0]["type"] == "epistemic_structure"
        assert d["observations"][0]["value"] == "observational"
        assert "Turing" in d["observations"][0]["evidence"]
