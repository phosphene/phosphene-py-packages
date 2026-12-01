---
uri: meta/agents/py-packages
owner: platform-team
status: living
updated: 2026-12-01
---

# AGENTS.md — Phosphene Python Package Distribution Hub

## 1. Canonical Release Architecture
`phosphene/phosphene-py-packages` is the **single canonical distribution hub** for public Phosphene Python wheels and source distributions.
- Standalone or monorepo repositories (`phosphene/stanza`, `phosphene/refverify`, `phosphene/woodchipper`) hold primary source code and development test harnesses.
- `phosphene/phosphene-py-packages/packages/*` holds the published, standalone distribution packages consumed by autonomous agents, external tools, and subprojects.

## 2. Ingestion & Update Checklist
Adding or updating a package in this repository requires four atomic changes in a single Pull Request:
1. **Sync Directory:** Vendor or sync the package source under `packages/<package-name>/`.
2. **Register Workspace Member:** Register the package in the root `pyproject.toml` under `[tool.uv.sources]`.
3. **Update Manifest:** Declare the package in `packages.toml` with its current version and upstream source pointer.
4. **CI Smoke Test:** Add an import verification check in `.github/workflows/build-and-release.yml`.
5. **Catalog Documentation:** Update the included packages table in `README.md`.

## 3. Release & Tagging Policy
- **Merging to `main` does NOT automatically publish wheel release assets.**
- Publishing requires pushing a SemVer Git tag (`vX.Y.Z`, e.g. `v1.1.0`).
- Pushing the tag triggers `.github/workflows/build-and-release.yml`, which compiles all distributions in `packages/*` and attaches them directly to the corresponding GitHub Release.
