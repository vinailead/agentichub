# Architecture & Implementation Plan — Banking Domain Pack

## 1. Workflow Pattern (6-Stage Durable `StateGraphHarness`)
**Security Gateway → Core Banking Investigation → Hybrid Policy RAG → Deterministic Statutory Math → Producer & 2-Layer Independent Checker → HITL Gate & Idempotent Ledger Post**

```
[security_gateway]             -> Redact PII + Unicode-hardened Prompt-Injection Screen (fail-closed)
         ↓
[investigate_core_banking]     -> Load customer/account/transaction context via SQLAlchemy 2.0
         ↓
[retrieve_reg_e_policy]        -> Hybrid Okapi BM25 + dense EmbeddingProvider + RRF (k=60) over reg_e_policy.md
         ↓
[compute_statutory_rules]      -> Deterministic 12 CFR Part 1005 deadlines & liability math (statutory.py)
         ↓
[producer_and_checker]         -> 3-Track Model Router (response_validator-gated) + 2-layer Independent Checker
         ↓
[hitl_gate_and_ledger_post]    -> Mandatory TIER_2 HITL interrupt(), NHI RBAC MCP action & idempotent ledger write
```

## 2. Context Budget Allocation (Target <= 1,800 Input Tokens)
- System prompt + strict JSON schema + confidence rubric: ~380 tokens (cached)
- Retrieved Reg-E / CFPB policy chunks (top-3 hybrid RRF): ~650 tokens
- Core banking & deterministic statutory summary: ~120 tokens
- Redacted customer dispute narrative (`<untrusted_customer_narrative>`): ~250–600 tokens
- Output structured JSON: ~160–240 tokens

## 3. MCP Tool Contracts & NHI Scopes
NHI Principal: `agent:banking-dispute-triage-v1`
Allowed Scopes: `["banking.policy:read", "banking.case:draft", "banking.credit:provisional_write", "banking.cfpb:escalate"]`

| Tool Name | Risk Tier | Required Scope | HITL Required? |
| :--- | :--- | :--- | :--- |
| `lookup_reg_e_rule` | `TIER_0` | `banking.policy:read` | No |
| `draft_customer_resolution` | `TIER_1` | `banking.case:draft` | No |
| `issue_provisional_credit` | `TIER_2` | `banking.credit:provisional_write` | **Yes (Mandatory)** |
| `file_cfpb_escalation` | `TIER_2` | `banking.cfpb:escalate` | **Yes (Mandatory)** |

## 4. Storage, Auditability & Observability
- **Persistence:** SQLAlchemy 2.0 (`Numeric(12, 2)` / `Decimal`), Alembic migrations, PostgreSQL 16 (`docker-compose.yml`) or SQLite WAL for local dev/tests.
- **Audit Chain:** SHA-256 hash-chained append-only `AuditLog` (`prev_hash` → `entry_hash`) verified via `/api/banking/audit/verify`.
- **Observability:** `TraceCollector` OTel-compatible spans + opt-in OTLP/HTTP JSON export to Jaeger (`OTEL_EXPORTER_OTLP_ENDPOINT`).
