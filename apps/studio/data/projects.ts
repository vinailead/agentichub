export type ProjectStatus = "Live" | "In Progress" | "Prototype" | "Archived";

export interface Project {
  id: string;
  name: string;
  pattern?: string;
  businessProblem?: string;
  description: string;
  status: ProjectStatus;
  startedAt: string; // ISO date
  url?: string;
  tech: string[];
  icon: string;
  // Cycles the theme's 3 accent roles across cards for visual variety,
  // same pattern as the Skills section.
  accent: 0 | 1 | 2;
}

export const PROJECTS: Project[] = [
  {
    id: "agentichub",
    name: "AgenticHub (Enterprise ADLC Platform)",
    pattern: "Spec Discovery · ADLC Core · 5 Vertical Packs · HITL",
    businessProblem:
      "Enterprises need proof that agentic AI can run with zero stray decisions, RBAC zero-leak, PII masking, and Frontier vs. Open-Weight cost control.",
    description:
      "A unified, public Forward-Deployed Engineering platform combining Two-Pass LangGraph Spec Discovery, a hardened ADLC Core Engine, 5 benchmarked vertical packs (Banking, Telecom, Insurance, Retail, Marketing), a live SSE/HITL Ops Workbench, and OpenTelemetry traces.",
    status: "Live",
    startedAt: "2026-12-17",
    tech: ["Python", "FastAPI", "MCP v2", "Next.js", "Frontier + Open-Weight"],
    icon: "hub",
    accent: 0,
  },
  {
    id: "telecom-call-intelligence",
    name: "Telecom Call Intelligence",
    pattern: "Multi-Agent Evaluator Graph",
    businessProblem: "Manual QA covers <2% of contact-center calls and misses systemic cost drivers.",
    description:
      "A production-grade, multi-agent LangGraph pipeline that extracts 70+ structured fields from real telecom call transcripts, scores extraction quality against a 100-point QA model, and synthesizes board-level cost and AI-resolvability recommendations.",
    status: "Live",
    startedAt: "2026-05-17",
    tech: ["LangGraph", "Multi-Agent", "QA Scoring"],
    icon: "graphic_eq",
    accent: 0,
  },
  {
    id: "rag-portfolio",
    name: "RAG Portfolio",
    pattern: "Grounded Hybrid RAG",
    businessProblem: "Teams struggle to compare retrieval architectures across distinct enterprise domains.",
    description:
      "Five production-grade retrieval-augmented-generation applications — HR policy Q&A, contract review, marketing content, technical docs search, and an IT helpdesk agent — built on Groq, Qdrant, Milvus, and Weaviate.",
    status: "Live",
    startedAt: "2026-09-07",
    url: "https://rag-portfolio-web.vercel.app",
    tech: ["Groq", "Qdrant", "Milvus", "Weaviate"],
    icon: "database",
    accent: 2,
  },
  {
    id: "signalharvest-ai",
    name: "SignalHarvest AI",
    pattern: "5-Agent Pipeline",
    businessProblem: "Public regulatory and complaint feeds are too noisy for sales and risk teams to triage manually.",
    description:
      "A five-agent pipeline (Sentinel, Classifier, Scorer, Curator, Publisher) that turns public lead signals, including CFPB complaint data, into a ranked, curated intelligence feed.",
    status: "Live",
    startedAt: "2026-08-25",
    tech: ["Multi-Agent", "CFPB Data", "Lead Intelligence"],
    icon: "search",
    accent: 0,
  },
  {
    id: "pulseguard-ai",
    name: "PulseGuard AI",
    pattern: "Human-in-the-Loop Copilot",
    businessProblem: "Contact-center supervisors spot churn and escalation risk only after the call ends.",
    description:
      "A human-copilot platform for telecom customer experience — surfaces at-risk conversations to agents in real time instead of replacing them.",
    status: "In Progress",
    startedAt: "2026-06-14",
    tech: ["Human-Copilot", "Real-Time", "CX"],
    icon: "support_agent",
    accent: 2,
  },
  {
    id: "shanti-news",
    name: "Shanti News",
    pattern: "Editorial Verification Pipeline",
    businessProblem: "News aggregators optimize for outrage rather than verified sourcing and editorial balance.",
    description:
      "A low-anxiety, zero-clickbait Indian news app: every headline is attributed to a named verified publisher, sensitive stories are opt-in blurred, and a daily edition guarantees editorial balance.",
    status: "Live",
    startedAt: "2026-09-08",
    tech: ["News", "Editorial AI", "India"],
    icon: "newspaper",
    accent: 1,
  },
  {
    id: "clearspend",
    name: "Clearspend",
    pattern: "Multimodal Extraction",
    businessProblem: "Manual expense logging fails because users abandon spreadsheets within two weeks.",
    description:
      "A personal-finance Android app: parses SMS bank alerts automatically and uses Gemini to read receipt photos, so a monthly budget builds itself instead of being manually logged.",
    status: "Prototype",
    startedAt: "2026-06-10",
    tech: ["Android", "Gemini", "SMS Parsing"],
    icon: "account_balance_wallet",
    accent: 1,
  },
];
