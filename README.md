# phosphene-py-packages

Public distribution repository for Phosphene ecosystem Python packages.

This repository provides standalone distributions of core Phosphene libraries for consumption by autonomous agents, external tools, and sub-projects without requiring private repository tokens or submodules.

---

## Included Packages

| Package | Description | Version | Upstream Repo |
|---|---|---|---|
| **`phosphene-core`** | Shared foundation models & axiomatic base classes (`InvariantStatic`, `MutableDynamic`, etc.) | `0.1.0` | `phosphene/woodchipper` |
| **`phosphene-mdrag`** | Extensible Scientific Markdown Orchestration engine (block rules, morphisms, discovery) | `0.1.0` | `phosphene/woodchipper` |
| **`phosphene-frontmatters`** | Graduated discovery registry & contract management for platform markdown assets | `0.1.0` | `phosphene/woodchipper` |
| **`phosphene-spatiograph`** | Categorical graph semantics, geospatial lattices, and topological coordinate spaces | `0.1.0` | `phosphene/woodchipper` |
| **`phosphene-myths`** | Comparative mythology graph schemas, motif indices & structural lineage primitives | `0.1.0` | `phosphene/woodchipper` |
| **`phosphene-imi-wordpress`** | WordPress publishing & syndicate transport adapters for Independent Media Institute | `1.0.0` | `phosphene/woodchipper` |
| **`phosphene-refverify`** | Scholarly citation verification, relational SQLite ledger, and verbatim quote QC | `0.2.0` | `phosphene/refverify` |
| **`phosphene-holonomy`** | Differential-geometric state preservation, non-abelian hysteresis & macroevolutionary diversification | `0.1.0` | `phosphene/woodchipper` |
| **`phosphene-stanza`** | Sovereign semiotic and epistemic workbench for structured markdown, living registries, and close reading | `0.1.0` | `phosphene/stanza` |

---

## Installation

### Via `uv` / `pip` directly from Git

Any package can be installed without cloning or private keys using standard Git dependency specifications:

```bash
# Add phosphene-stanza
uv add "phosphene-stanza @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-stanza"

# Add phosphene-refverify
uv add "phosphene-refverify @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-refverify"

# Add phosphene-holonomy
uv add "phosphene-holonomy @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-holonomy"

# Add phosphene-mdrag
uv add "phosphene-mdrag @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-mdrag"

# Add phosphene-core
uv add "phosphene-core @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-core"
```

Or declare them directly in your project's `pyproject.toml`:

```toml
[project]
dependencies = [
    "phosphene-core @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-core",
    "phosphene-stanza @ git+https://github.com/phosphene/phosphene-py-packages.git#subdirectory=packages/phosphene-stanza",
]
```

### Via Pre-built Wheels (GitHub Releases)

Tagged releases provide `.whl` artifacts attached directly to GitHub Releases:

```bash
uv pip install "https://github.com/phosphene/phosphene-py-packages/releases/download/v1.0.0/phosphene_mdrag-0.1.0-py3-none-any.whl"
```

---

## CI / Release Automation

* **Build & Verification:** Every push and pull request triggers `.github/workflows/build-and-release.yml`, which validates workspace drift, builds wheels for all packages in `packages/*`, and tests cross-package imports in a clean virtual environment.
* **Release Publishing:** Pushing a tag (e.g. `v1.1.0`) automatically builds and publishes the distribution wheels as release assets on GitHub Releases.
