# Changelog

All notable changes to **AgenticHub** are documented here, traced directly to repository history.

---

## [Unreleased]

### Added
- Enterprise ADLC & GitHub governance docs: [`PRD.md`](PRD.md), [`SECURITY.md`](SECURITY.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), `CHANGELOG.md`, and safe [`.env.example`](.env.example).

---

## [0.1.0] — 2026-12-22

### Added
- **Unified Public AgenticHub Monorepo** (`8152012`): Consolidated ADLC Core Engine (`src/adlc_core/`), 5 vertical Domain Packs (`banking`, `telecom`, `insurance`, `retail`, `marketing`), Two-Pass Spec-Driven Discovery (`src/agents/spec_discovery.py`), Live Ops Workbench (`apps/workbench`), and Public SSG Studio (`apps/studio`).
- **Proof-First Studio Experience** (`0e2d502`, `6b6049b`, `14e042e`): Buyer-first hero, interactive architecture blueprints, 4-pillar *Evidence-Only Pledge*, unified theme tokens/typography, and 5 proof-first FDE sections.
- **Multi-Stack Orchestration Decision Matrix** (`0e2d502`, `b89165c`): Documented coexistence of `StateGraphHarness`, `LangGraph`, and pluggable `WorkflowRuntime` adapters (`local`, `dbos`, `temporal`).

### Fixed
- **CI & Cross-Platform Build Reliability** (`8cd8a03`): Formatted dataset script, aligned `@types/node` with Vitest 5, and fixed Linux `npm install` in `.github/workflows/ci.yml`.
- **Typing, Benchmark Isolation & Routing** (`761cd55`, `29644c6`): Resolved strict `mypy` errors, removed unused `ProviderKeysDrawer`, isolated benchmark exports, hardened FastAPI typing, fixed marketing pack routing, formatted Python, and updated `uv.lock`.

### Docs
- **Repository Synchronization** (`b89165c`): Synced `README.md`, ADR-001 through ADR-010 (`docs/adr/README.md`), master plan, and engineering journey with live AgenticHub state.
