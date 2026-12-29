export type WorkflowTrigger = "cron" | "event" | "webhook" | "batch";

export type TemplateDomain =
  | "banking"
  | "telecom"
  | "insurance"
  | "retail"
  | "marketing"
  | "ops";

export interface AdlcTemplate {
  id: string;
  title: string;
  domain: TemplateDomain;
  domainLabel: string;
  trigger: WorkflowTrigger;
  triggerLabel: string;
  schedule?: string;
  orchestration: string[];
  summary: string;
  benchmarkPackId?: "banking" | "telecom" | "insurance" | "retail" | "marketing";
  workbenchRoute?: string;
  workbenchLabel?: string;
  stack: string[];
  icon: string;
  agentPrompt: string;
}

export const WORKFLOW_TRIGGERS: Array<{ id: WorkflowTrigger | "all"; label: string }> = [
  { id: "all", label: "All Schedules" },
  { id: "cron", label: "Scheduled" },
  { id: "event", label: "Real-Time" },
  { id: "webhook", label: "On New Claim" },
  { id: "batch", label: "Batch" },
];

export const TEMPLATE_DOMAINS: Array<{ id: TemplateDomain | "all"; label: string }> = [
  { id: "all", label: "All Domains" },
  { id: "banking", label: "Banking" },
  { id: "telecom", label: "Telecom" },
  { id: "insurance", label: "Insurance" },
  { id: "retail", label: "Retail" },
  { id: "marketing", label: "Marketing" },
  { id: "ops", label: "Ops & Evals" },
];

export const ADLC_TEMPLATES: AdlcTemplate[] = [
  {
    id: "banking",
    title: "Banking Dispute Handler",
    domain: "banking",
    domainLabel: "Banking",
    trigger: "event",
    triggerLabel: "Real-time",
    orchestration: ["Rule Check", "Triage", "Policy Check", "Human Sign-Off"],
    summary:
      "Handles customer dispute triage while masking personal data, applying rules first, and requiring human sign-off before any refund.",
    benchmarkPackId: "banking",
    workbenchRoute: "/",
    workbenchLabel: "Open Dispute Workbench",
    stack: ["LangGraph", "SSE", "OpenTelemetry"],
    icon: "account_balance",
    agentPrompt: `Build a Banking Dispute Handler agent workflow:
- Trigger: real-time SSE event stream per dispute case
- Step 1 (Track 0, $0 LLM): deterministic PII redaction, prompt-injection block, Reg-E eligibility rules
- Step 2 (Tiered Hybrid): classify dispute with fast open-weight model; escalate ambiguous cases to frontier model
- Step 3 (HITL Gate): hard TIER_2 write-lock requiring human approval before any refund/ledger write
- Observability: emit OpenTelemetry spans per step with token and USD cost accounting.`,
  },
  {
    id: "daily-signalharvest-digest",
    title: "Daily SignalHarvest Digest",
    domain: "ops",
    domainLabel: "Ops & Evals",
    trigger: "cron",
    triggerLabel: "Daily · 7 AM",
    schedule: "0 7 * * *",
    orchestration: ["Daily Scan", "Filter", "Score", "Morning Brief"],
    summary:
      "Scans public complaint and market feeds every morning, ranks the highest-priority signals, and sends a ready-to-read briefing.",
    stack: ["Cron", "Multi-Agent", "SQLite"],
    icon: "schedule",
    agentPrompt: `Build a self-orchestrating Daily SignalHarvest Digest workflow:
- Trigger: cron schedule "0 7 * * *" (UTC)
- Agents: Sentinel (fetch CFPB/public feeds) -> Classifier (dedupe & categorize) -> Scorer (rank urgency/fit) -> Curator (synthesize top 10 with source citations) -> Publisher (send Slack/email digest)
- Reliability: checkpoint each agent output, retry transient HTTP failures with backoff, skip LLM when zero new records match.`,
  },
  {
    id: "nightly-rsi-drift-auditor",
    title: "Nightly Eval & RSI Auditor",
    domain: "ops",
    domainLabel: "Ops & Evals",
    trigger: "cron",
    triggerLabel: "Nightly · 2 AM",
    schedule: "0 2 * * *",
    orchestration: ["Nightly Test", "Drift Check", "Propose Fix", "Human Review"],
    summary:
      "Tests live workflows overnight for quality drops or cost spikes, and queues proposed fixes for human approval before anything changes.",
    stack: ["Cron", "Evals", "OpenTelemetry"],
    icon: "autorenew",
    agentPrompt: `Build a Nightly Eval & RSI Drift Auditor workflow:
- Trigger: cron schedule "0 2 * * *" (UTC)
- Step 1: replay golden calibration dataset against active prompt/model version
- Step 2: verify immutable security invariants (0% PII leakage, 100% injection block, TIER_2 write lock)
- Step 3: if Macro-F1 drops or cost rises >10%, propose bounded prompt/threshold mutation and open a review ticket
- Governance: never auto-promote to production; require human approval (HITL) to merge.`,
  },
  {
    id: "telecom",
    title: "Telecom Churn & Bill Triage",
    domain: "telecom",
    domainLabel: "Telecom",
    trigger: "event",
    triggerLabel: "Real-time",
    orchestration: ["Rule Check", "Sort Issue", "AI Analysis", "Agent Handoff"],
    summary:
      "Resolves routine billing questions with fixed rules and routes at-risk customers to live agents with full context.",
    benchmarkPackId: "telecom",
    workbenchRoute: "/telecom",
    workbenchLabel: "Open Telecom Workbench",
    stack: ["Python", "FastAPI", "Tiered Hybrid"],
    icon: "graphic_eq",
    agentPrompt: `Build a Telecom Churn & Bill Triage agent workflow:
- Trigger: incoming support ticket queue event
- Step 1 (Track 0): deterministic account checks, plan rules, PII redaction
- Step 2: route predictable billing questions to templates; send nuanced churn/escalation intents to tiered hybrid LLM
- Step 3: flag high-churn accounts for live agent queue with cited context summary.`,
  },
  {
    id: "insurance",
    title: "Insurance FNOL & Policy Check",
    domain: "insurance",
    domainLabel: "Insurance",
    trigger: "webhook",
    triggerLabel: "On new claim",
    orchestration: ["Claim Intake", "Extract Details", "Policy Check", "Adjuster Review"],
    summary:
      "Reads incoming claims, checks policy coverage with cited clauses, and flags unusual or high-value claims for an adjuster.",
    benchmarkPackId: "insurance",
    workbenchRoute: "/insurance",
    workbenchLabel: "Open Insurance Workbench",
    stack: ["Webhook", "Hybrid RAG", "Evals"],
    icon: "shield",
    agentPrompt: `Build an Insurance FNOL & Policy Check workflow:
- Trigger: authenticated webhook POST on new claim intake
- Step 1: deterministic schema validation + PII redaction
- Step 2: extract claim entities and cross-check policy coverage with mandatory clause citations
- Step 3: route flagged anomaly/high-value claims to adjuster HITL review queue.`,
  },
  {
    id: "retail",
    title: "Retail Returns & Support Ops",
    domain: "retail",
    domainLabel: "Retail",
    trigger: "batch",
    triggerLabel: "Hourly batch",
    schedule: "0 * * * *",
    orchestration: ["Load Orders", "Return Rules", "Exception AI", "Ops Action"],
    summary:
      "Checks standard return eligibility with plain software first, using AI only for damaged items and tricky exceptions.",
    benchmarkPackId: "retail",
    workbenchRoute: "/packs/retail",
    workbenchLabel: "Open Retail Workbench",
    stack: ["Batch", "Rules Engine", "Tiered LLM"],
    icon: "inventory_2",
    agentPrompt: `Build a Retail Returns & Support Ops workflow:
- Trigger: hourly batch run ("0 * * * *") over open return requests
- Step 1 (Track 0): deterministic return-window, order-status, and SKU eligibility checks
- Step 2: run LLM sentiment & photo/note triage only on exceptions
- Step 3: auto-draft customer replies and queue high-value refunds for human sign-off.`,
  },
  {
    id: "marketing",
    title: "Digital Marketing QA & Routing",
    domain: "marketing",
    domainLabel: "Marketing",
    trigger: "batch",
    triggerLabel: "Daily batch",
    schedule: "0 8 * * *",
    orchestration: ["Daily Load", "Brand Check", "Sort Risk", "Campaign Team"],
    summary:
      "Reviews campaign content and audience feedback for brand-safety issues while keeping customer data private.",
    benchmarkPackId: "marketing",
    workbenchRoute: "/packs/marketing",
    workbenchLabel: "Open Digital Marketing Workbench",
    stack: ["Batch", "Guardrails", "OTel"],
    icon: "campaign",
    agentPrompt: `Build a Digital Marketing QA & Routing workflow:
- Trigger: daily scheduled batch ("0 8 * * *")
- Step 1: PII scrubbing and brand-compliance regex/policy checks
- Step 2: tiered hybrid classification for campaign sentiment, compliance risk, and lead intent
- Step 3: export structured telemetry and route approved items to campaign ops.`,
  },
];
