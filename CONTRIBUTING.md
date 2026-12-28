# Contributing to AgenticHub

Thank you for your interest in contributing to **AgenticHub**. Every change should preserve offline reproducibility (`$0` API spend), strict typing, and deterministic governance guarantees.

---

## 1. Local Development Setup

Prerequisites: **Python 3.12**, **`uv`**, and **Node.js 22**.

```bash
# 1. Copy safe env template (optional for offline tests)
cp .env.example .env

# 2. Install Python dependencies (offline dev extra)
uv sync --extra dev

# 3. Start services as needed
make dev-engine      # FastAPI ADLC Engine on http://127.0.0.1:8000
make dev-workbench   # Next.js 16 Ops Workbench on http://127.0.0.1:3001
make dev-studio      # Next.js 16 Public Studio on http://127.0.0.1:3000
```

Optional Docker stack (Postgres 16 + API + optional Jaeger OTLP):

```bash
docker compose up -d postgres api
# With Jaeger observability UI on http://127.0.0.1:16686:
docker compose --profile observability up -d
```

---

## 2. Offline Verification Pyramid (Required Before PR)

All checks run offline with **zero paid LLM API calls**:

```bash
make verify
```

Or run each gate individually (mirrors `.github/workflows/ci.yml`):

```bash
# Backend
uv run ruff check .
uv run ruff format --check .
uv run mypy src packs
uv run pytest

# Ops Workbench
cd apps/workbench && npm run typecheck && npm run lint && npm run test && npm run build

# Public Studio
cd apps/studio && npm run lint && npm run test && npm run build
```

---

## 3. Repository Standards

- **Python 3.12+:** Complete type annotations (`disallow_untyped_defs = true` in `pyproject.toml`), `ruff` formatting (`line-length = 100`), Pydantic v2 models at boundaries, and `Decimal` for monetary math.
- **TypeScript:** Strict mode across `apps/workbench` and `apps/studio`; validate REST/SSE payloads at the network boundary with Zod.
- **Security & Governance:** Never commit secrets, `.env` files, or unredacted PII. Any new state-mutating tool registered in `MCPToolRegistry` must use `RiskTier.TIER_2` and enforce HITL approval.
- **ADRs:** Record significant architectural trade-offs in [`docs/adr/README.md`](docs/adr/README.md) with the strongest rejected alternative.
- **Claims vs. Evidence:** Do not edit committed benchmark numbers in `artifacts/benchmarks/*.json` by hand or overstate test/coverage results.

---

## 4. Adding a New Vertical Domain Pack

1. Create `packs/<pack_id>/` following existing Wave 2 packs (`retail`, `marketing`) with `problem.md`, `spec.md`, `policies/`, golden eval set (including adversarial cases), and pack manifest.
2. Register the `DomainPackManifest` so `GET /api/manifests` exposes it automatically.
3. Reuse `src/adlc_core/` (`gateway`, `harness`, `router`, `observability`, `evals`, `rsi`) instead of duplicating infrastructure.
4. Confirm the pack renders in `apps/workbench` at `/packs/<pack_id>` without duplicating frontend route templates.
5. Add offline `pytest` coverage and run `make verify`.

---

## 5. Pull Request Checklist

- [ ] `make verify` passes locally (offline, `$0` API spend)
- [ ] No secrets, `.env` files, or raw PII included in the diff
- [ ] Architectural changes documented in `docs/adr/README.md` or `docs/architecture.md`
- [ ] Commit messages follow Conventional Commits (`feat:`, `fix:`, `docs:`, `style:`, `refactor:`, `test:`)
- [ ] PR stays scoped to a single cohesive change
