# Security Policy — AgenticHub

AgenticHub is a public Forward-Deployed Engineering (FDE) reference platform demonstrating defense-in-depth controls for agentic AI systems. All security invariants documented below map directly to deterministic code in this repository.

---

## 1. Supported Versions

| Version | Status |
| :--- | :--- |
| `main` (`0.1.x`) | Active development — security fixes applied directly |

---

## 2. Implemented Defense-in-Depth Controls

| Layer | Module | Control |
| :--- | :--- | :--- |
| **Pre-LLM PII Redaction** | `src/adlc_core/gateway/pii.py` | Redacts PII/PHI/CPNI before persistence and LLM invocation; enforces separator-stripped digit-sequence leak detection on outputs. |
| **Prompt-Injection Defense** | `src/adlc_core/gateway/injection.py` | Applies Unicode NFKC normalization and strips zero-width characters before screening untrusted inputs; pairs with `<untrusted_customer_narrative>` delimiter isolation in prompts. |
| **Non-Human Identity (NHI) RBAC** | `src/adlc_core/gateway/rbac.py` | `NHIPolicyEnforcer.authorize()` raises `PolicyViolationError` if an agent lacks `required_scope` for a tool. |
| **Mandatory `TIER_2` HITL Lock** | `src/adlc_core/gateway/rbac.py`, `src/adlc_core/harness/mcp.py` | `MCPToolRegistry.invoke()` hard-blocks any `RiskTier.TIER_2` (state-mutating write) call unless `hitl_approved=True`, raising `RequiresHITLApproval`. |
| **Independent Compliance Checker** | `src/adlc_core/harness/`, `packs/*` | Layer 1 deterministic policy checks plus optional Layer 2 adversarial Checker LLM without Producer Chain-of-Thought. Any `"block"` finding forces `TIER_2` HITL escalation. |
| **Tamper-Evident Audit Log** | `packs/*/db/`, `docs/adr/README.md` (ADR-004) | Append-only SHA-256 hash-chained `AuditLog` (`prev_hash` → `entry_hash`) verifiable via audit verification routes. |
| **Idempotent Financial Writes** | `packs/banking/`, `docs/adr/README.md` (ADR-001) | Exact `Decimal` / `Numeric(12, 2)` arithmetic and unique `idempotency_key` inside atomic transactions prevent double-posted credits. |
| **Cost & Budget Circuit Breaker** | `src/adlc_core/observability/tokenomics.py` | Per-domain `TokenomicsLedger` (`adlc_token_ledger`) tracks token usage, cache hits, USD cost, and daily budget limits (`check_budget`). |
| **Restricted CORS & Local Bindings** | `docker-compose.yml` | API, Postgres, Workbench, and optional Jaeger ports bind to `127.0.0.1`; `ADLC_CORS_ORIGINS` restricts browser origins explicitly (no wildcard `*`). |
| **Least-Privilege CI** | `.github/workflows/ci.yml` | Declares top-level `permissions: contents: read` and passes empty API key env vars (`""`) to offline backend test jobs. |

---

## 3. Secrets & BYOK Handling

- Never commit `.env` files, API keys, JWT secrets, or production credentials. Use [`.env.example`](.env.example) as a safe local template.
- In `apps/workbench`, Bring-Your-Own-Key (BYOK) credentials are intended for session-only use and are not committed to disk or benchmark artifacts.
- Set a strong random `ADLC_JWT_SECRET` and override `POSTGRES_PASSWORD` (default `sentinel_dev_only` in `docker-compose.yml` is strictly for local dev) before any non-local deployment.

---

## 4. Known Boundaries (Honest Disclosure)

- `src/adlc_core/harness/mcp.py` implements an **in-process MCP-style tool registry** (`MCPToolRegistry`) enforcing NHI scopes and `TIER_2` HITL locks. External stdio/SSE MCP server transports require additional network/sandbox isolation if added.
- `WorkflowRuntime` currently implements the `local` adapter (`StateGraphHarness` + SQLite/Postgres checkpoints). Requesting unimplemented adapters (`dbos`, `temporal`) fails explicitly with `NotImplementedError` rather than silently downgrading durability.
- `apps/studio` is a static SSG storefront reading committed JSON artifacts; it holds no secrets and exposes no live LLM endpoints.

---

## 5. Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities involving secrets, PII bypasses, prompt-injection escapes, or authorization bypasses.

Instead, report privately via **GitHub Security Advisories** on [`vinailead/agentichub`](https://github.com/vinailead/agentichub/security/advisories/new) with:
- A concise description of the issue and affected file(s)
- Minimal reproduction steps (using offline/mock mode—never real customer data or live keys)
- Suggested remediation or severity assessment (if known)
