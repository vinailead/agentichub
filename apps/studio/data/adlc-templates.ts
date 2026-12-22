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
  { id: "all", label: "All Triggers" },
  { id: "cron", label: "Cron" },
  { id: "event", label: "Event" },
  { id: "webhook", label: "Webhook" },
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
    triggerLabel: "Event · SSE",
    orchestration: ["Track 0 Gate", "Triage Agent", "Policy Check", "HITL Lock"],
    summary:
      "Multi-agent dispute resolution with PII masking, Track 0 deterministic routing, and hard TIER_2 approval locks.",
    benchmarkPackId: "banking",
    workbenchRoute: "/disputes",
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
    triggerLabel: "Cron · Daily",
    schedule: "0 7 * * *",
    orchestration: ["Cron 07:00", "Sentinel", "Classifier", "Scorer", "Digest"],
    summary:
      "Self-orchestrating 5-agent cron pipeline that scans CFPB and public feeds, scores lead intent, and publishes a morning brief.",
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
    triggerLabel: "Cron · Nightly",
    schedule: "0 2 * * *",
    orchestration: ["Cron 02:00", "Golden Eval", "Drift Check", "RSI Gate", "PR Alert"],
    summary:
      "Scheduled evaluator that runs golden datasets overnight, checks Macro-F1 and cost drift, and queues HITL-approved prompt updates.",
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
    triggerLabel: "Event · Queue",
    orchestration: ["Track 0 Gate", "Intent Router", "Hybrid LLM", "Escalation"],
    summary:
      "High-volume telecom care workflow separating deterministic billing rules from semantic churn and escalation triage.",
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
    triggerLabel: "Webhook · API",
    orchestration: ["Webhook", "Doc Extractor", "Policy RAG", "HITL Review"],
    summary:
      "First-notice-of-loss intake pipeline combining schema extraction, policy grounding, and fraud-risk human review.",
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
    triggerLabel: "Batch · Hourly",
    schedule: "0 * * * *",
    orchestration: ["Batch Fetch", "Return Rules", "Sentiment AI", "Ops Action"],
    summary:
      "Automated returns triage using zero-LLM eligibility checks first, escalating damaged or high-value cases to AI.",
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
    triggerLabel: "Batch · Daily",
    schedule: "0 8 * * *",
    orchestration: ["Daily Batch", "Brand Guard", "Tiered Classifier", "Campaign Hub"],
    summary:
      "Multi-step campaign and feedback routing pipeline with policy guardrails and zero-leak audience data handling.",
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
