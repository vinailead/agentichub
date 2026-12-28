# System Design — AgenticHub

![AgenticHub System Design Diagram](system-design.svg)

- **Editable Whiteboard Source:** [`system-design.excalidraw`](system-design.excalidraw) *(open at [excalidraw.com](https://excalidraw.com) or with the VS Code / Antigravity Excalidraw extension)*
- **Related Docs:** [`../architecture.md`](../architecture.md) · [`../adr/README.md`](../adr/README.md) · [`../../PRD.md`](../../PRD.md)

---

## Architecture Trade-Offs: Why Design X Over Design Y

| Decision Area | Chosen (X) | Rejected Alternative (Y) | Why X Works Better Here | When You'd Switch to Y |
| :--- | :--- | :--- | :--- | :--- |
| **Workflow Runtime** | `StateGraphHarness` (`local`) behind `WorkflowRuntime` port + LangGraph for `/discovery` | Mandatory Temporal cluster or Kafka from day 1 | Regulated vertical packs need guaranteed stage ordering, exact `Decimal` math, and `$0` local ops overhead. LangGraph fits cyclic `interrupt()` intake Q&A cleanly. | Multi-team, multi-week SLA workflows requiring distributed event-sourced replay (`dbos` → `temporal` adapters). |
| **Retrieval (Policy RAG)** | In-process Okapi BM25 + `EmbeddingProvider` Protocol fused via RRF (`k=60`) | External vector DB cluster + paid embedding API | Small authoritative policy corpora (~25 clauses) gain negligible recall from a separate vector DB while adding latency, cost, and VPC egress risk. | Multi-million-chunk corpora requiring distributed ANN indexing (`fastembed` / pgvector / Qdrant). |
| **Security & Governance** | Deterministic code controls (`gateway/pii.py`, `injection.py`, `NHIPolicyEnforcer`, `TIER_2` HITL lock) | Prompt-only safety instructions | System prompts are advisory and bypassable via indirect injection or obfuscation; deterministic gates fail closed even if the LLM is compromised. | Never replace code gates with prompts—add defense-in-depth WAF/SSO layers around them in multi-tenant prod. |
| **Model Routing** | 3-track router (`Open-Weight`, `Frontier`, `Tiered Hybrid`) + Pydantic `response_validator` | Frontier-only routing for every request | Cuts cost per 1k runs sharply on Wave 1 packs while escalating schema-invalid or low-confidence outputs deterministically instead of trusting plain `json.loads()`. | Ultra-low-volume workflows where engineering simplicity outweighs API spend. |
| **UI Streaming** | Server-Sent Events (SSE) + Zod discriminated unions | WebSockets or polling | Agent execution traces are unidirectional server→client; SSE traverses proxies cleanly, supports `AbortController`, and keeps `TIER_2` HITL writes on explicit idempotent `POST` routes. | True bidirectional low-latency voice/audio streaming (WebRTC/LiveKit). |
| **Auditability** | Append-only SHA-256 hash-chained `AuditLog` | Standard mutable application log table | Tampering becomes mathematically detectable via `/audit/verify` without extra external infrastructure. | High-volume compliance orgs exporting into WORM object storage / immutable SIEM. |
