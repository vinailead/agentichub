export interface EngagementTrack {
  id: string;
  phase: string;
  title: string;
  duration: string;
  bestFor: string;
  summary: string;
  deliverables: string[];
  icon: string;
  accent: 0 | 1 | 2;
}

export const ENGAGEMENT_TRACKS: EngagementTrack[] = [
  {
    id: "assessment",
    phase: "01 / Audit",
    title: "Workflow & AI Value Assessment",
    duration: "2–3 weeks",
    bestFor: "Teams with manual bottlenecks who want ROI clarity before spending on build.",
    summary:
      "I shadow your operators, trace where time and errors actually accumulate, and separate workflows that need plain software from the ones where AI moves unit economics.",
    deliverables: [
      "End-to-end workflow map with latency, error, and cost baselines",
      "Prioritized use-case register scored on feasibility, data readiness, and payback",
      "Explicit 'do not use AI here' list to prevent wasted pilot spend",
      "90-day sequencing plan ready for executive sign-off",
    ],
    icon: "troubleshoot",
    accent: 0,
  },
  {
    id: "architecture",
    phase: "02 / Design",
    title: "Architecture & Solution Selection",
    duration: "2–4 weeks",
    bestFor: "Teams choosing between prompting, RAG, workflows, agents, or SaaS vendors.",
    summary:
      "I design lean, durable agent harnesses and context layers that meet your accuracy and latency targets, select model tiers without vendor lock-in, and lock executable specs and eval gates before code scales.",
    deliverables: [
      "Spec-driven architecture (spec.md, durable StateGraphs, just-in-time retrieval, model routing)",
      "Build-vs-buy trade-off memo with projected tokenomics and infra unit costs",
      "Active metadata, lineage, NHI runtime policy, and interrupt() HITL specification",
      "Golden calibration dataset and decoupled Producer/Checker eval rubric",
    ],
    icon: "architecture",
    accent: 1,
  },
  {
    id: "build",
    phase: "03 / Ship",
    title: "Hands-On Build & Production Handoff",
    duration: "4–8 weeks",
    bestFor: "Teams that want a working system in production, not a slide deck.",
    summary:
      "I ship the production harness, wire durable checkpoints, MCP connectors, and Producer/Checker QA gates, calibrate in shadow mode against real traffic, and hand off clean runbooks to your engineers.",
    deliverables: [
      "Durable StateGraph harness, MCP tool contracts, and super-step OTel observability",
      "Automated Producer/Checker QA gates and regression checks on every spec or model change",
      "Shadow-mode calibration report benchmarked against SME human judgment",
      "Executable specs, runbooks, and handover sessions for internal engineers",
    ],
    icon: "deployed_code",
    accent: 2,
  },
];

export interface FlowNode {
  label: string;
  role: "input" | "process" | "gate" | "output";
}

export interface SolutionPattern {
  id: string;
  scenario: string;
  shortLabel: string;
  recommendedPattern: string;
  complexity: "Low" | "Medium" | "High" | "Non-AI";
  summary: string;
  whyNotHeavier: string;
  standardsRef: string[];
  evalFocus: string;
  nodes: FlowNode[];
}

export const SOLUTION_PATTERNS: SolutionPattern[] = [
  {
    id: "support-triage",
    scenario: "High-volume customer support & ticket triage",
    shortLabel: "Support Triage",
    recommendedPattern: "Classifier + Deterministic Routing Workflow",
    complexity: "Low",
    summary:
      "Classify intent, sentiment, and account context with a fast, low-cost model, then route each case down a fixed, auditable path with strict escalation rules.",
    whyNotHeavier:
      "An open-ended autonomous agent adds latency and unpredictable tool calls to high-volume queues. Fixed routing handles predictable volume cheaply and hands edge cases to humans cleanly.",
    standardsRef: ["Routing Workflow", "Frontier + Open-Weight Tiering"],
    evalFocus: "Intent F1, false-deflection rate, and escalation recall on sensitive intents.",
    nodes: [
      { label: "Incoming Ticket", role: "input" },
      { label: "Fast Classifier", role: "process" },
      { label: "Policy & Risk Gate", role: "gate" },
      { label: "Self-Serve or Agent Queue", role: "output" },
    ],
  },
  {
    id: "knowledge-qa",
    scenario: "Internal policy, contract & SOP search",
    shortLabel: "Knowledge & RAG",
    recommendedPattern: "Hybrid RAG with Mandatory Citations",
    complexity: "Medium",
    summary:
      "Index versioned documents with metadata filters, combine dense and keyword retrieval with reranking, and require every generated claim to cite a retrieved source span.",
    whyNotHeavier:
      "Fine-tuning bakes stale policies into model weights and cannot prove where an answer came from. Grounded retrieval updates in minutes and stays auditable.",
    standardsRef: ["Enterprise Grounding", "Citation & Faithfulness Evals"],
    evalFocus: "Retrieval Recall@K, citation faithfulness, and abstention accuracy when docs lack the answer.",
    nodes: [
      { label: "User Query", role: "input" },
      { label: "Hybrid Search + Rerank", role: "process" },
      { label: "Citation Verifier", role: "gate" },
      { label: "Attributed Answer", role: "output" },
    ],
  },
  {
    id: "document-qa",
    scenario: "Call transcripts & multi-step compliance QA",
    shortLabel: "Transcript & Doc QA",
    recommendedPattern: "Orchestrator–Evaluator Graph Pipeline",
    complexity: "High",
    summary:
      "Break extraction, schema validation, and rubric scoring into explicit LangGraph stages so each step is narrow, testable, and independently debuggable.",
    whyNotHeavier:
      "Stuffing 70+ extraction fields and a 100-point QA rubric into a single prompt causes silent omissions. Staged graph execution isolates errors and makes score drifts visible.",
    standardsRef: ["Evaluator-Optimizer Graph", "Typed Structured Outputs"],
    evalFocus: "Field-level extraction precision, rubric inter-rater agreement with human QA leads.",
    nodes: [
      { label: "Transcript / Doc", role: "input" },
      { label: "Schema Extractor", role: "process" },
      { label: "100-Pt QA Scorer", role: "gate" },
      { label: "Board & Ops Report", role: "output" },
    ],
  },
  {
    id: "regulated-copilot",
    scenario: "Regulated or high-stakes customer decisions",
    shortLabel: "Human Copilot",
    recommendedPattern: "Human-in-the-Loop Real-Time Copilot",
    complexity: "Medium",
    summary:
      "Surface risk signals, policy snippets, and drafted next actions directly to the operator in real time while keeping the human as the final decision maker.",
    whyNotHeavier:
      "When a single wrong action triggers compliance exposure or customer churn, silent full automation costs more than it saves. Every operator edit also creates labeled eval data.",
    standardsRef: ["HITL Oversight Gate", "Defense-in-Depth Guardrails"],
    evalFocus: "Operator acceptance rate, handle-time reduction, and zero unapproved policy actions.",
    nodes: [
      { label: "Live Context", role: "input" },
      { label: "Risk & Action Draft", role: "process" },
      { label: "Human Approval", role: "gate" },
      { label: "Logged Action + Feedback", role: "output" },
    ],
  },
  {
    id: "rule-based-ops",
    scenario: "Structured data syncing & fixed-rule reporting",
    shortLabel: "Skip AI",
    recommendedPattern: "Deterministic Software (Do Not Use AI)",
    complexity: "Non-AI",
    summary:
      "When inputs are already structured and business rules are explicit, write deterministic SQL, Python, or API automation instead of introducing probabilistic model variance.",
    whyNotHeavier:
      "Calling an LLM for arithmetic, fixed reconciliation, or rigid ETL adds token spend, latency, and hallucination risk with zero upside. Good consulting saves you from bad AI projects.",
    standardsRef: ["Deterministic First", "Workload-to-Pattern Fit"],
    evalFocus: "Unit tests, schema contracts, and zero-variance execution.",
    nodes: [
      { label: "Structured Input", role: "input" },
      { label: "Typed Rules / SQL", role: "process" },
      { label: "Schema Assertion", role: "gate" },
      { label: "100% Repeatable Output", role: "output" },
    ],
  },
];

export interface IndustryStandard {
  id: string;
  provider: string;
  framework: string;
  tagline: string;
  principles: string[];
  inPractice: string;
  accent: 0 | 1 | 2;
}

export const INDUSTRY_STANDARDS: IndustryStandard[] = [
  {
    id: "workflows",
    provider: "Context & Harness Engineering",
    framework: "Lean Harnesses, Context Budgets & Durable StateGraphs",
    tagline:
      "Treat context as a strict budget, lean on the model over brittle glue, and checkpoint every super-step.",
    principles: [
      "Prevent context rot using just-in-time retrieval, progressive disclosure, and bounded context budgets instead of stuffing raw histories into prompts.",
      "Build durable StateGraph harnesses with persistent thread_id checkpoints and dynamic interrupt() / Command(resume=...) pauses for human-in-the-loop oversight.",
      "Drive delivery through spec-driven engineering (executable spec.md, plan.md, tasks.md) and explicit read-only-by-default tool boundaries.",
    ],
    inPractice:
      "Every engagement begins with deterministic triage and an executable spec. We only introduce agentic loops where the step count genuinely cannot be known up front.",
    accent: 0,
  },
  {
    id: "evals",
    provider: "Evals & Tokenomics",
    framework: "Producer/Checker Gates & Tiered Model Routing",
    tagline:
      "Never let an agent grade its own homework. Decoupled evaluators and tiered routing beat prompt guesswork.",
    principles: [
      "Decouple generation from verification using independent Producer/Checker gates, SME-calibrated golden datasets, and deterministic schema assertions.",
      "Route routine classification and extraction to fast open-weight or small models, reserving frontier reasoning models for high-ambiguity synthesis.",
      "Validate every write-capable system in shadow mode first—measuring MAE, recall, and false-escalation rates before granting live write permissions.",
    ],
    inPractice:
      "Every delivery includes a runnable eval harness and shadow-mode scorecard so your team can swap frontier or open-weight models without rewriting workflow code.",
    accent: 1,
  },
  {
    id: "grounding",
    provider: "Active Metadata & MCP",
    framework: "Lineage-Aware Context Layer & Runtime Policy Enforcement",
    tagline:
      "Model capability is rarely the enterprise bottleneck—governed, lineage-aware context is.",
    principles: [
      "Ground agents in an active metadata and lineage context layer rather than static catalogs so upstream schema drift never causes silent hallucinations.",
      "Expose enterprise tools through risk-tiered Model Context Protocol (MCP) contracts with Non-Human Identity (NHI) least-privilege scoping.",
      "Enforce dynamic PII redaction, prompt-injection screening, and hard evidence-sufficiency abstention at runtime before inference or write-back.",
    ],
    inPractice:
      "During discovery, I map lineage, metadata freshness, and NHI access boundaries up front so prototypes clear enterprise security review without rewrites.",
    accent: 2,
  },
  {
    id: "governance",
    provider: "Observability & ADLC",
    framework: "Super-Step Replay, Provenance & Human Accountability",
    tagline:
      "Design for step-level replay, regulatory traceability, and hard write-locks from day one.",
    principles: [
      "Instrument every super-step, checkpoint write, and MCP tool invocation with OpenTelemetry spans, token accounting, and replayable audit trails.",
      "Enforce read-only-by-default execution with blast-radius diffs and role-gated human approval before any state-mutating system-of-record write.",
      "Capture every operator edit or override into a structured correction log that continuously calibrates prompts, rubrics, and eval suites.",
    ],
    inPractice:
      "High-stakes workflows ship with shadow-mode validation, column-to-decision provenance, and operator review queues built for regulated production operations.",
    accent: 0,
  },
];

export interface ConsultingFaq {
  question: string;
  answer: string;
}

export const CONSULTING_FAQS: ConsultingFaq[] = [
  {
    question: "How do you decide whether a workflow actually needs AI?",
    answer:
      "I start by mapping the current process with the people who run it: volume, handle time, error cost, and where unstructured judgment actually happens. If a rule engine, SQL pipeline, or UI fix solves 90% of the pain, I will tell you to build that instead of paying for LLM tokens and maintenance.",
  },
  {
    question: "Should we use proprietary frontier APIs or self-hosted open-source models?",
    answer:
      "Usually a deliberate mix. Because the architecture and eval harness are model-agnostic, we benchmark frontier reasoning models against fast open-weight models on your actual data — balancing accuracy, data residency, latency, and unit cost without vendor lock-in.",
  },
  {
    question: "How do we know an AI system is accurate enough before customers see it?",
    answer:
      "We build a golden evaluation set from your real historical cases and run the system in shadow mode first. You see field-level accuracy, groundedness, latency, and cost per run compared against your current human baseline before anything goes live.",
  },
  {
    question: "Can you work alongside our internal engineering and ops teams?",
    answer:
      "Yes — that is the default. I work directly with operations leads to define the problem and evaluation rubric, and pair with your engineers so the architecture, codebase, and runbooks stay clean and maintainable after handoff.",
  },
];
