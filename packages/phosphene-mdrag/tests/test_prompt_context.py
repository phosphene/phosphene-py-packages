import pytest
from pathlib import Path

from phosphene.mdrag.prompt_context import (
    append_context_block,
    chain_pipeline_context,
    extract_operators,
    extract_tensions,
    filter_operators,
    filter_tensions,
    format_operator_block,
    format_tension_block,
    generate_reading_guidance,
    init_pipeline_context,
    load_registry,
    parse_edn,
    render_pipeline_prompt,
    with_ast_nanopass_guidance,
    with_custom_context,
    with_reading_guidance,
)

MOCK_OPERATORS_EDN = """
{:registry/domain :domain/lexical-operators
 :registry/version "1.0.0"
 :registry/operator-clusters
 {:cluster/surface
  {:operators
   {:lex.op/deferred-introduction
    {:id :lex.op/deferred-introduction
     :doc "Token introduced with scare-quotes."
     :arity :unary
     :affordance :boundary-setting
     :surface-markers [:typography/single-quotes]
     :empirical-witnesses
     [{:source "Wisdom 1951 §2"
       :tokens ["'negative'" "'positive'"]}]}}}}}
"""

MOCK_TENSIONS_EDN = """
{:registry/domain :domain/semantic-tensions
 :registry/version "1.0.0"
 :registry/tension-records
 [{:tension/id :tension/equilibrium
   :tension/headword "equilibrium"
   :tension/commutes? false
   :tension/type :eviction-with-reassignment
   :tension/note "Splits between mechanical rest and death."
   :tension/local-senses
   [{:local/registry :domain/lexical-operators
     :local/sense "Physical rest"
     :witness "Wisdom 1951 p. 7"}]}]}
"""


def test_parse_edn_and_extraction():
    ops_reg = parse_edn(MOCK_OPERATORS_EDN)
    assert ops_reg[":registry/domain"] == ":domain/lexical-operators"
    ops = extract_operators(ops_reg)
    assert len(ops) == 1
    assert ":lex.op/deferred-introduction" in ops

    tens_reg = parse_edn(MOCK_TENSIONS_EDN)
    assert tens_reg[":registry/domain"] == ":domain/semantic-tensions"
    tens = extract_tensions(tens_reg)
    assert len(tens) == 1
    assert ":tension/equilibrium" in tens


def test_filtering():
    ops_reg = parse_edn(MOCK_OPERATORS_EDN)
    ops = extract_operators(ops_reg)

    filtered_set = filter_operators(ops, {":lex.op/deferred-introduction"})
    assert len(filtered_set) == 1

    filtered_empty = filter_operators(ops, {":lex.op/non-existent"})
    assert len(filtered_empty) == 0

    filtered_aff = filter_operators(ops, ":boundary-setting")
    assert len(filtered_aff) == 1

    tens_reg = parse_edn(MOCK_TENSIONS_EDN)
    tens = extract_tensions(tens_reg)

    non_comm = filter_tensions(tens, ":non-commuting")
    assert len(non_comm) == 1

    hw = filter_tensions(tens, "equilibrium")
    assert len(hw) == 1

    hw_missing = filter_tensions(tens, "homeostasis")
    assert len(hw_missing) == 0


def test_formatting():
    ops_reg = parse_edn(MOCK_OPERATORS_EDN)
    ops = extract_operators(ops_reg)
    op_block = format_operator_block(":lex.op/deferred-introduction", ops[":lex.op/deferred-introduction"])

    assert "#### Operator: `:lex.op/deferred-introduction`" in op_block
    assert "Token introduced with scare-quotes." in op_block
    assert "Wisdom 1951 §2" in op_block
    assert "'negative', 'positive'" in op_block

    tens_reg = parse_edn(MOCK_TENSIONS_EDN)
    tens = extract_tensions(tens_reg)
    ten_block = format_tension_block(":tension/equilibrium", tens[":tension/equilibrium"])

    assert '#### Semantic Tension: `:tension/equilibrium` (Headword: "equilibrium")' in ten_block
    assert "**Commutes?**: `false`" in ten_block
    assert "Splits between mechanical rest and death." in ten_block
    assert "Physical rest" in ten_block


def test_generate_reading_guidance():
    ops_reg = parse_edn(MOCK_OPERATORS_EDN)
    ops = extract_operators(ops_reg)
    tens_reg = parse_edn(MOCK_TENSIONS_EDN)
    tens = extract_tensions(tens_reg)

    guidance = generate_reading_guidance(
        operators=ops,
        tensions=tens,
        stratum=":stratum/cybernetics-1940-1955",
        focus_headwords=["equilibrium"],
    )

    assert "## Epistemic Guidance & Knowledge Optics [stratum/cybernetics-1940-1955]" in guidance
    assert "> **Priority Focus Headwords**: `equilibrium`" in guidance
    assert "### Active Lexical Operators" in guidance
    assert "### Active Non-Commuting Semantic Tensions" in guidance


def test_abstract_pipeline_context_chaining():
    ops_reg = parse_edn(MOCK_OPERATORS_EDN)
    tens_reg = parse_edn(MOCK_TENSIONS_EDN)
    registries = {
        ":domain/lexical-operators": ops_reg,
        ":domain/semantic-tensions": tens_reg,
    }

    initial_state = init_pipeline_context(
        payload="Target text paragraph to rewrite.",
        registries=registries,
        metadata={"stage": "nanopass-surgery"},
    )

    chained = chain_pipeline_context(
        initial_state,
        with_reading_guidance({
            "stratum": "cybernetics-history",
            "focus_headwords": ["equilibrium"],
        }),
        with_ast_nanopass_guidance(
            target_coordinate="[:content 2 :content 1]",
            invariants=["Preserve blockquote quotation verbatim", "Zero ellipsis"],
            allowed_mutations=["Replace heading text", "Add logic fence"],
            grammar_fences=["```clojure:logic/statement", "```clojure:logic/boundary"],
        ),
        with_custom_context(
            "Lattice Graph Constraints",
            "Ensure all newly asserted entity coordinates join the root lattice.",
        ),
    )

    assert len(chained["context_blocks"]) == 3
    assert chained["payload"] == "Target text paragraph to rewrite."

    prompt = render_pipeline_prompt(chained)
    assert "## Pipeline Execution Context" in prompt
    assert "Active Lexical Operators" in prompt
    assert "Active Non-Commuting Semantic Tensions" in prompt
    assert "### Monotonic AST Nanopass Constraints" in prompt
    assert "- **Target Coordinate**: `[:content 2 :content 1]`" in prompt
    assert "Surrounding unmodeled nodes, prose, and metadata must remain 100% bitwise immutable." in prompt
    assert "### Lattice Graph Constraints" in prompt
    assert "### Input Payload\n\nTarget text paragraph to rewrite." in prompt


def test_live_edn_registries():
    root = Path("/home/node/.openclaw/workspace")
    ops_path = root / "meta/edn-registry/edn/lexical_operators.edn"
    tens_path = root / "meta/edn-registry/edn/semantic_tensions.edn"

    if ops_path.exists() and tens_path.exists():
        ops_reg = load_registry(ops_path)
        tens_reg = load_registry(tens_path)

        ops = extract_operators(ops_reg)
        tens = extract_tensions(tens_reg)

        assert len(ops) >= 10
        assert len(tens) >= 5

        non_commuting = filter_tensions(tens, ":non-commuting")
        assert len(non_commuting) >= 4

        guidance = generate_reading_guidance(
            operators=filter_operators(ops, {":lex.op/deferred-introduction", ":lex.op/evicted-token-reassignment"}),
            tensions=non_commuting,
            stratum=":stratum/cybernetics-history",
            focus_headwords=["equilibrium", "adaptation"],
        )

        assert "equilibrium" in guidance
        assert "adaptation" in guidance
        assert "Wisdom" in guidance
