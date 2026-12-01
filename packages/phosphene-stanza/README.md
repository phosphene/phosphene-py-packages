# stanza

Sovereign semiotic and epistemic workbench for structured markdown, living registries, and close reading.

## Architecture

```text
phosphene/stanza/
├── registry/
│   ├── style-guide/           # Positive predications, definitory stand-ups, chiasms (EDN + Markdown)
│   └── close-reads/           # Certified author dossiers (Lane, Mitchell, Woese, Stanier)
├── data/
│   ├── corpora/               # Primary source text spans and page coordinate maps
│   └── indexes/               # CoordinateIndex precomputed byte offsets and key caches
├── lib/
│   ├── python/                # phosphene-stanza (InvariantStatic models, indexer, formatters, CLI)
│   └── clojure/               # phosphene/stanza (spec.alpha definitions, chain grammars, logic)
└── docs/                      # The Stanza Ethos, naming discipline, coordinate registers
```

## Guiding Principles

1. **Standard Markdown Primitives Only:** Dual-readable by humans in any editor, POSIX-seekable on disk. Zero synthetic Pandoc-style `:::` container markup.
2. **Dual HTML Anchor & Sovereign Coordinate Tagging:** Every addressable unit carries `<a id="..."></a>` and namespaced coordinates (`:domain/coord`).
3. **Zero-Ellipsis Verbatim Invariant:** Verbatim passages reject all `...` and `…` elisions.
4. **Hickey–Tellman Naming Discipline:** Epistemic units are named for their sovereign sense (`:epistemic/observation`, `:epistemic/generalization`, `:epistemic/deductive-apparatus`), not arbitrary ordinal numbers.
5. **Pure Functional DFT Design:** Core logic is referentially transparent and testable with zero mocks.
