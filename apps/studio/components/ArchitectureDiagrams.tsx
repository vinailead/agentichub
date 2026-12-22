"use client";

import Link from "next/link";
import { useState } from "react";

export type ConceptDiagramId =
  | "triage"
  | "harness"
  | "context-mcp"
  | "durable-hitl"
  | "shadow-evals"
  | "tokenomics";

interface ConceptBlueprint {
  id: ConceptDiagramId;
  code: string;
  title: string;
  headline: string;
  summary: string;
  invariants: string[];
  liveSlug: string;
  liveLabel: string;
}

export const CONCEPT_BLUEPRINTS: ConceptBlueprint[] = [
  {
    id: "triage",
    code: "01",
    title: "Workflow Selection",
    headline: "Use standard software for fixed rules, and reserve AI agents for judgment-heavy work.",
    summary:
      "Before building anything, every workflow is checked for structure, ambiguity, and error cost. Predictable logic stays in regular code; AI models handle unstructured decisions and multi-step judgment.",
    invariants: [
      "No model spend on fixed rules, math, or predictable data pipelines",
      "Clean handoff between standard code checks and AI reasoning",
      "Expected cost and payback estimated before engineering begins",
    ],
    liveSlug: "compliance-qa",
    liveLabel: "Compliance QA",
  },
  {
    id: "harness",
    code: "02",
    title: "Multi-Step Agents",
    headline: "Structure complex tasks with clear planning, clean context, and focused subtasks.",
    summary:
      "Long tasks break down inside a single chat loop as context fills up. Structured agents track a step-by-step plan, keep large tool outputs out of the main prompt, and delegate focused work to dedicated sub-agents.",
    invariants: [
      "Tracked step-by-step planning for multi-step work",
      "Context compaction so long runs stay accurate",
      "Focused sub-agents return concise, verified results",
    ],
    liveSlug: "banking",
    liveLabel: "Banking Reg-E Triage",
  },
  {
    id: "context-mcp",
    code: "03",
    title: "Data Access & MCP",
    headline: "Connect agents to live, permission-checked company data instead of stale copies.",
    summary:
      "Most enterprise AI issues come from bad data access, not weak models. Role-based permissions, fresh sources, and tiered MCP gateways ensure an agent only sees what the user is allowed to read or draft.",
    invariants: [
      "Role-based access enforced at the MCP gateway before model calls",
      "Source freshness checks prevent answers based on outdated policies",
      "Separate permissions for Read, Draft, and Write-Locked actions",
    ],
    liveSlug: "insurance",
    liveLabel: "Insurance Policy RAG",
  },
  {
    id: "durable-hitl",
    code: "04",
    title: "Checkpoints & Approvals",
    headline: "Save progress at every step and pause for human sign-off before high-impact actions.",
    summary:
      "Production agents must recover cleanly from failures and never make unapproved changes. Saved checkpoints let runs resume after restarts, and approval pauses let a manager review the exact change before it executes.",
    invariants: [
      "Saved checkpoints recover cleanly from interruptions",
      "Approval pauses show the exact before-and-after change",
      "Every manager sign-off is recorded in a permanent audit log",
    ],
    liveSlug: "ops-action",
    liveLabel: "Ops Action (HITL)",
  },
  {
    id: "shadow-evals",
    code: "05",
    title: "Shadow Testing & Evals",
    headline: "Verify accuracy against your team's decisions in shadow mode before going live.",
    summary:
      "Never let a model grade its own work. Real traffic runs in read-only shadow mode, scored against expert-reviewed examples with clear accuracy thresholds before customers ever see an output.",
    invariants: [
      "Zero live writes or customer messages during shadow trials",
      "Tracks accuracy, recall, and false-escalation rates independently",
      "Human corrections feed straight back into the evaluation suite",
    ],
    liveSlug: "marketing",
    liveLabel: "Marketing Compliance QA",
  },
  {
    id: "tokenomics",
    code: "06",
    title: "Cost & Model Routing",
    headline: "Use fast, lower-cost models for routine steps and flagship models for hard reasoning.",
    summary:
      "Sending every classification or extraction step to the most expensive model breaks the budget. Shared evaluations let you route routine volume to faster, smaller models while caching repeated context.",
    invariants: [
      "65–80% lower model costs through tiered model routing",
      "Prompt caching and tighter context cut response times",
      "Tracks exact token and dollar cost for every workflow run",
    ],
    liveSlug: "telecom",
    liveLabel: "Telecom Churn & QA",
  },
];

function SvgDefs() {
  return (
    <defs>
      <marker
        id="arrow-dark"
        viewBox="0 0 10 10"
        refX="8.5"
        refY="5"
        markerWidth="7"
        markerHeight="7"
        orient="auto-start-reverse"
      >
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#0C0C0C" />
      </marker>
      <marker
        id="arrow-purple"
        viewBox="0 0 10 10"
        refX="8.5"
        refY="5"
        markerWidth="7"
        markerHeight="7"
        orient="auto-start-reverse"
      >
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#8A05FF" />
      </marker>
      <marker
        id="arrow-muted"
        viewBox="0 0 10 10"
        refX="8.5"
        refY="5"
        markerWidth="7"
        markerHeight="7"
        orient="auto-start-reverse"
      >
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#6B6B6B" />
      </marker>
      <pattern id="bp-dots" width="16" height="16" patternUnits="userSpaceOnUse">
        <circle cx="1.5" cy="1.5" r="0.9" fill="#E3E3E3" />
      </pattern>
    </defs>
  );
}

export function ConceptSvg({ id }: { id: ConceptDiagramId }) {
  return (
    <svg
      viewBox="0 0 880 280"
      className="h-auto w-full select-none"
      role="img"
      aria-label={`Architectural diagram for ${id}`}
    >
      <SvgDefs />
      <rect x="0" y="0" width="880" height="280" fill="#FFFFFF" />
      <rect x="0" y="0" width="880" height="280" fill="url(#bp-dots)" />

      {id === "triage" && (
        <g>
          {/* Input Node */}
          <rect x="28" y="104" width="150" height="72" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="103" y="133" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Business Workflow
          </text>
          <text x="103" y="153" textAnchor="middle" fontSize="10" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            Volume · Risk · Data
          </text>

          <line x1="178" y1="140" x2="232" y2="140" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Decision Diamond / Gate */}
          <rect x="236" y="96" width="168" height="88" fill="#E7DBFF" stroke="#8A05FF" strokeWidth="1.5" />
          <text x="320" y="124" textAnchor="middle" fontSize="10" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            DETERMINISM GATE
          </text>
          <text x="320" y="144" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Structured &amp; Fixed Rules?
          </text>
          <text x="320" y="164" textAnchor="middle" fontSize="9.5" fill="#4D4D4D" fontFamily="JetBrains Mono, monospace">
            Ambiguity &amp; Exception Audit
          </text>

          {/* Upper Path: YES -> Plain Software */}
          <path d="M 404 120 L 456 120 L 456 68 L 512 68" fill="none" stroke="#6B6B6B" strokeWidth="1.5" markerEnd="url(#arrow-muted)" />
          <rect x="424" y="54" width="64" height="18" fill="#FFFFFF" />
          <text x="456" y="66" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            YES
          </text>

          <rect x="516" y="34" width="334" height="68" fill="#F5F5F5" stroke="#0C0C0C" strokeWidth="1.5" strokeDasharray="4 3" />
          <text x="534" y="58" fontSize="10" fontWeight="600" fill="#4D4D4D" fontFamily="JetBrains Mono, monospace">
            SKIP AI · $0 TOKEN SPEND
          </text>
          <text x="534" y="77" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Deterministic Software (SQL / Typed API)
          </text>
          <text x="534" y="93" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            100% repeatable · Zero hallucination surface · Lowest TCO
          </text>

          {/* Lower Path: NO -> Agentic Harness */}
          <path d="M 404 160 L 456 160 L 456 206 L 512 206" fill="none" stroke="#8A05FF" strokeWidth="1.75" markerEnd="url(#arrow-purple)" />
          <rect x="414" y="192" width="84" height="18" fill="#FFFFFF" />
          <text x="456" y="204" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#8A05FF" fontFamily="JetBrains Mono, monospace">
            NO / HYBRID
          </text>

          <rect x="516" y="160" width="334" height="86" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="534" y="184" fontSize="10" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            AGENTIC HARNESS · GOVERNED AI
          </text>
          <text x="534" y="205" fontSize="12" fontWeight="600" fill="#FFFFFF" fontFamily="Inter, sans-serif">
            Scoped Workflow or Multi-Step Agent
          </text>
          <text x="534" y="226" fontSize="9.5" fill="#D4D4D4" fontFamily="Inter, sans-serif">
            Unstructured text · Multi-system reasoning · Human approval gates
          </text>
        </g>
      )}

      {id === "harness" && (
        <g>
          {/* Outer Harness Boundary */}
          <rect x="196" y="20" width="490" height="240" fill="#F5F5F5" fillOpacity="0.85" stroke="#8A05FF" strokeWidth="1.5" strokeDasharray="5 4" />
          <rect x="210" y="10" width="210" height="20" fill="#8A05FF" />
          <text x="315" y="24" textAnchor="middle" fontSize="10" fontWeight="600" fill="#FFFFFF" fontFamily="JetBrains Mono, monospace">
            LONG-HORIZON AGENT HARNESS
          </text>

          {/* Input Goal */}
          <rect x="24" y="104" width="132" height="72" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="90" y="133" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Goal / Spec
          </text>
          <text x="90" y="152" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            spec.md · KPIs
          </text>
          <line x1="156" y1="140" x2="216" y2="140" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Planner */}
          <rect x="220" y="54" width="160" height="74" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="300" y="77" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            01 · PLANNING
          </text>
          <text x="300" y="96" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Task Decomposition
          </text>
          <text x="300" y="114" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Tracked plan &amp; checkpoints
          </text>

          {/* Context Manager */}
          <rect x="220" y="160" width="160" height="74" fill="#E7DBFF" stroke="#581CCB" strokeWidth="1.5" />
          <text x="300" y="183" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            02 · CONTEXT
          </text>
          <text x="300" y="202" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Offload &amp; Compact
          </text>
          <text x="300" y="220" textAnchor="middle" fontSize="9.5" fill="#4D4D4D" fontFamily="Inter, sans-serif">
            Workspace FS · Anti-rot
          </text>

          {/* Bidirectional link Planner <-> Context */}
          <line x1="300" y1="128" x2="300" y2="156" stroke="#581CCB" strokeWidth="1.5" markerEnd="url(#arrow-purple)" />

          {/* Fan-out to Isolated Subagents */}
          <path d="M 380 91 L 434 91 L 434 68 L 466 68" fill="none" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <path d="M 380 91 L 466 140" fill="none" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <path d="M 380 91 L 434 91 L 434 212 L 466 212" fill="none" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Subagent 1 */}
          <rect x="470" y="42" width="194" height="52" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="567" y="64" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Isolated Subagent A
          </text>
          <text x="567" y="81" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            Research / Live Retrieval
          </text>

          {/* Subagent 2 */}
          <rect x="470" y="114" width="194" height="52" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="567" y="136" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Isolated Subagent B
          </text>
          <text x="567" y="153" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            Policy / Data Analysis
          </text>

          {/* Subagent 3 */}
          <rect x="470" y="186" width="194" height="52" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="567" y="208" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Independent Evaluator
          </text>
          <text x="567" y="225" textAnchor="middle" fontSize="9.5" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            Citation &amp; Rubric Check
          </text>

          {/* Output */}
          <line x1="664" y1="140" x2="718" y2="140" stroke="#8A05FF" strokeWidth="1.75" markerEnd="url(#arrow-purple)" />
          <rect x="722" y="96" width="134" height="88" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="789" y="128" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            VERIFIED OUTPUT
          </text>
          <text x="789" y="148" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#FFFFFF" fontFamily="Inter, sans-serif">
            Executive Brief
          </text>
          <text x="789" y="166" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="Inter, sans-serif">
            or Audited Action
          </text>
        </g>
      )}

      {id === "context-mcp" && (
        <g>
          {/* Left: Enterprise Systems */}
          <rect x="26" y="34" width="164" height="52" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="108" y="57" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Policies &amp; SOPs
          </text>
          <text x="108" y="73" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            Versioned Docs
          </text>

          <rect x="26" y="114" width="164" height="52" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="108" y="137" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            CRM &amp; Helpdesk
          </text>
          <text x="108" y="153" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            CRM · ERP · Ticketing
          </text>

          <rect x="26" y="194" width="164" height="52" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="108" y="217" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Billing &amp; Warehouse
          </text>
          <text x="108" y="233" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            Ledger · SQL · Lineage
          </text>

          {/* Lines to Active Metadata */}
          <line x1="190" y1="60" x2="246" y2="118" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <line x1="190" y1="140" x2="246" y2="140" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <line x1="190" y1="220" x2="246" y2="162" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Active Metadata & Lineage Layer */}
          <rect x="250" y="52" width="176" height="176" fill="#E7DBFF" stroke="#581CCB" strokeWidth="1.5" />
          <text x="338" y="80" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            CONTEXT LAYER
          </text>
          <text x="338" y="104" textAnchor="middle" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Active Metadata
          </text>
          <text x="338" y="122" textAnchor="middle" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            &amp; Data Lineage
          </text>
          <line x1="274" y1="140" x2="402" y2="140" stroke="#581CCB" strokeWidth="1" strokeDasharray="3 3" />
          <text x="338" y="162" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="JetBrains Mono, monospace">
            • Freshness checks
          </text>
          <text x="338" y="180" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="JetBrains Mono, monospace">
            • Dynamic PII masking
          </text>
          <text x="338" y="198" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="JetBrains Mono, monospace">
            • Schema-drift guard
          </text>

          <line x1="426" y1="140" x2="478" y2="140" stroke="#8A05FF" strokeWidth="1.75" markerEnd="url(#arrow-purple)" />

          {/* Risk-Tiered MCP Gateway */}
          <rect x="482" y="34" width="194" height="212" fill="#F5F5F5" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="579" y="58" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            MCP GATEWAY (RBAC / NHI)
          </text>

          <rect x="498" y="72" width="162" height="44" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.25" />
          <text x="579" y="92" textAnchor="middle" fontSize="10" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            TIER_0 · READ ONLY
          </text>
          <text x="579" y="107" textAnchor="middle" fontSize="9" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Role-scoped search &amp; lookup
          </text>

          <rect x="498" y="128" width="162" height="44" fill="#FFFFFF" stroke="#8A05FF" strokeWidth="1.25" />
          <text x="579" y="148" textAnchor="middle" fontSize="10" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            TIER_1 · DRAFT
          </text>
          <text x="579" y="163" textAnchor="middle" fontSize="9" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Simulate diff &amp; buffer reply
          </text>

          <rect x="498" y="184" width="162" height="44" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.25" />
          <text x="579" y="204" textAnchor="middle" fontSize="10" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            TIER_2 · WRITE LOCK
          </text>
          <text x="579" y="219" textAnchor="middle" fontSize="9" fill="#D4D4D4" fontFamily="Inter, sans-serif">
            Blocked until human sign-off
          </text>

          <line x1="676" y1="140" x2="722" y2="140" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Grounded Agent */}
          <rect x="726" y="96" width="128" height="88" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="790" y="128" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            RUNTIME
          </text>
          <text x="790" y="148" textAnchor="middle" fontSize="12" fontWeight="600" fill="#FFFFFF" fontFamily="Inter, sans-serif">
            Grounded Agent
          </text>
          <text x="790" y="166" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="Inter, sans-serif">
            Zero-leak citations
          </text>
        </g>
      )}

      {id === "durable-hitl" && (
        <g>
          {/* Step 1: Investigate */}
          <rect x="24" y="64" width="150" height="76" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="99" y="88" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            SUPER-STEP 01
          </text>
          <text x="99" y="108" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Investigate &amp; Diff
          </text>
          <text x="99" y="125" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Before/after preview
          </text>

          <line x1="174" y1="102" x2="226" y2="102" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Step 2: Dynamic Interrupt */}
          <rect x="230" y="54" width="184" height="96" fill="#E7DBFF" stroke="#8A05FF" strokeWidth="1.75" />
          <text x="322" y="78" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            DYNAMIC INTERRUPT()
          </text>
          <text x="322" y="100" textAnchor="middle" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Execution Paused
          </text>
          <text x="322" y="119" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="Inter, sans-serif">
            State frozen to disk
          </text>
          <text x="322" y="135" textAnchor="middle" fontSize="9.5" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            thread_id checkpointed
          </text>

          {/* Persistent SQLite / Postgres Store underneath */}
          <line x1="322" y1="150" x2="322" y2="196" stroke="#581CCB" strokeWidth="1.5" strokeDasharray="3 3" markerEnd="url(#arrow-purple)" />
          <rect x="230" y="200" width="184" height="52" fill="#F5F5F5" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="322" y="222" textAnchor="middle" fontSize="10" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            DURABLE CHECKPOINTER
          </text>
          <text x="322" y="239" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            SQLite / Postgres state snapshot
          </text>

          <line x1="414" y1="102" x2="466" y2="102" stroke="#8A05FF" strokeWidth="1.75" markerEnd="url(#arrow-purple)" />

          {/* Step 3: Human Reviewer */}
          <rect x="470" y="54" width="176" height="96" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="558" y="78" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            HUMAN REVIEWER
          </text>
          <text x="558" y="100" textAnchor="middle" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Approve · Edit · Reject
          </text>
          <text x="558" y="119" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Role-verified decision
          </text>
          <text x="558" y="135" textAnchor="middle" fontSize="9.5" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            Command(resume=...)
          </text>

          <line x1="646" y1="102" x2="698" y2="102" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Step 4: Audited Write */}
          <rect x="702" y="64" width="154" height="76" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="779" y="88" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            AUDITED EXECUTION
          </text>
          <text x="779" y="108" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#FFFFFF" fontFamily="Inter, sans-serif">
            Commit + Receipt
          </text>
          <text x="779" y="125" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="Inter, sans-serif">
            Immutable audit log
          </text>
        </g>
      )}

      {id === "shadow-evals" && (
        <g>
          {/* Live Traffic */}
          <rect x="24" y="96" width="144" height="84" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="96" y="124" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            HISTORICAL / LIVE
          </text>
          <text x="96" y="144" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Traffic Mirror
          </text>
          <text x="96" y="162" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Tickets · Calls · Docs
          </text>

          <line x1="168" y1="138" x2="220" y2="138" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />

          {/* Shadow Harness */}
          <rect x="224" y="60" width="176" height="84" fill="#F5F5F5" stroke="#0C0C0C" strokeWidth="1.5" strokeDasharray="4 3" />
          <text x="312" y="84" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            SHADOW MODE (READ-ONLY)
          </text>
          <text x="312" y="104" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Agent Harness Run
          </text>
          <text x="312" y="124" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Zero customer-facing writes
          </text>

          {/* SME Golden Labels */}
          <rect x="224" y="168" width="176" height="68" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="312" y="193" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            SME GROUND TRUTH
          </text>
          <text x="312" y="213" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Golden Set + Overrides
          </text>

          {/* Arrows into Evaluator */}
          <path d="M 400 102 L 456 126" fill="none" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <path d="M 400 202 L 456 158" fill="none" stroke="#8A05FF" strokeWidth="1.5" markerEnd="url(#arrow-purple)" />

          {/* Decoupled Evaluator */}
          <rect x="460" y="76" width="192" height="124" fill="#E7DBFF" stroke="#8A05FF" strokeWidth="1.5" />
          <text x="556" y="100" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            INDEPENDENT EVALUATOR
          </text>
          <text x="556" y="121" textAnchor="middle" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Calibration Scorecard
          </text>
          <text x="556" y="145" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="JetBrains Mono, monospace">
            • Within ±1 Agreement
          </text>
          <text x="556" y="163" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="JetBrains Mono, monospace">
            • High-Risk Recall ≥ 95%
          </text>
          <text x="556" y="181" textAnchor="middle" fontSize="9.5" fill="#332D5D" fontFamily="JetBrains Mono, monospace">
            • False Escalation ≤ 5%
          </text>

          <line x1="652" y1="138" x2="704" y2="138" stroke="#8A05FF" strokeWidth="1.75" markerEnd="url(#arrow-purple)" />

          {/* Go / No-Go Gate */}
          <rect x="708" y="96" width="148" height="84" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="782" y="124" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            RELEASE GATE
          </text>
          <text x="782" y="144" textAnchor="middle" fontSize="12" fontWeight="600" fill="#FFFFFF" fontFamily="Inter, sans-serif">
            GO / NO-GO
          </text>
          <text x="782" y="162" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="Inter, sans-serif">
            Enable live rollout
          </text>
        </g>
      )}

      {id === "tokenomics" && (
        <g>
          {/* Request */}
          <rect x="24" y="102" width="146" height="76" fill="#FFFFFF" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="97" y="128" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#6B6B6B" fontFamily="JetBrains Mono, monospace">
            INCOMING TASK
          </text>
          <text x="97" y="148" textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Complexity Router
          </text>
          <text x="97" y="165" textAnchor="middle" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            + Prompt Cache
          </text>

          {/* Upper Route: 78% Open-Weight */}
          <path d="M 170 124 L 222 124 L 222 76 L 268 76" fill="none" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <rect x="194" y="64" width="54" height="18" fill="#FFFFFF" />
          <text x="221" y="76" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            ~78%
          </text>

          <rect x="272" y="34" width="286" height="84" fill="#F5F5F5" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="290" y="58" fontSize="9.5" fontWeight="600" fill="#0C0C0C" fontFamily="JetBrains Mono, monospace">
            FAST OPEN-WEIGHT / SMALL TIER
          </text>
          <text x="290" y="79" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Classification, Tagging &amp; Extraction
          </text>
          <text x="290" y="99" fontSize="9.5" fill="#6B6B6B" fontFamily="Inter, sans-serif">
            Llama / Qwen / Haiku / Flash · Sub-second · VPC-ready
          </text>

          {/* Lower Route: 22% Frontier */}
          <path d="M 170 156 L 222 156 L 222 204 L 268 204" fill="none" stroke="#8A05FF" strokeWidth="1.75" markerEnd="url(#arrow-purple)" />
          <rect x="194" y="192" width="54" height="18" fill="#FFFFFF" />
          <text x="221" y="204" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#8A05FF" fontFamily="JetBrains Mono, monospace">
            ~22%
          </text>

          <rect x="272" y="162" width="286" height="84" fill="#E7DBFF" stroke="#8A05FF" strokeWidth="1.5" />
          <text x="290" y="186" fontSize="9.5" fontWeight="600" fill="#581CCB" fontFamily="JetBrains Mono, monospace">
            FRONTIER REASONING TIER
          </text>
          <text x="290" y="207" fontSize="12" fontWeight="600" fill="#0C0C0C" fontFamily="Inter, sans-serif">
            Complex Planning &amp; Edge-Case Synthesis
          </text>
          <text x="290" y="227" fontSize="9.5" fill="#332D5D" fontFamily="Inter, sans-serif">
            Claude / GPT / Gemini · Escalated only when required
          </text>

          {/* Merge into OTel Ledger */}
          <path d="M 558 76 L 610 76 L 610 124 L 656 124" fill="none" stroke="#0C0C0C" strokeWidth="1.5" markerEnd="url(#arrow-dark)" />
          <path d="M 558 204 L 610 204 L 610 156 L 656 156" fill="none" stroke="#8A05FF" strokeWidth="1.5" markerEnd="url(#arrow-purple)" />

          <rect x="660" y="78" width="196" height="124" fill="#0C0C0C" stroke="#0C0C0C" strokeWidth="1.5" />
          <text x="758" y="104" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#CDCEFB" fontFamily="JetBrains Mono, monospace">
            OTEL &amp; COST LEDGER
          </text>
          <text x="758" y="126" textAnchor="middle" fontSize="12" fontWeight="600" fill="#FFFFFF" fontFamily="Inter, sans-serif">
            65–80% Lower Spend
          </text>
          <text x="758" y="148" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="JetBrains Mono, monospace">
            • Cost per 1K runs
          </text>
          <text x="758" y="166" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="JetBrains Mono, monospace">
            • p95 super-step latency
          </text>
          <text x="758" y="184" textAnchor="middle" fontSize="9.5" fill="#D4D4D4" fontFamily="JetBrains Mono, monospace">
            • Model-swap eval parity
          </text>
        </g>
      )}
    </svg>
  );
}

export function ArchitectureBlueprintGallery() {
  const [activeId, setActiveId] = useState<ConceptDiagramId>("triage");
  const current =
    CONCEPT_BLUEPRINTS.find((b) => b.id === activeId) ?? CONCEPT_BLUEPRINTS[0];

  return (
    <section id="architecture-blueprints" className="border border-[#E3E3E3] bg-[#FFFFFF]">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#E3E3E3] bg-[#F5F5F5] px-6 py-4">
        <div>
          <p className="font-mono text-[11px] font-medium text-[#581CCB] uppercase">
            Step-by-Step Delivery Standard
          </p>
          <h2 className="mt-0.5 text-lg font-semibold text-[#0C0C0C]">
            How Every System Above Moves From Scope to Production
          </h2>
        </div>
        <span className="font-mono text-[11px] text-[#6B6B6B]">
          Vendor-neutral controls applied across any model, cloud, or company stack
        </span>
      </div>

      {/* Interactive Blueprint Tabs */}
      <div className="grid grid-cols-2 divide-x divide-y divide-[#E3E3E3] border-b border-[#E3E3E3] sm:grid-cols-3 lg:grid-cols-6 lg:divide-y-0">
        {CONCEPT_BLUEPRINTS.map((bp) => {
          const active = bp.id === activeId;
          return (
            <button
              key={bp.id}
              type="button"
              onClick={() => setActiveId(bp.id)}
              className={`flex flex-col items-start px-4 py-3 text-left transition-colors ${
                active
                  ? "bg-[#0C0C0C] text-white"
                  : "bg-[#FFFFFF] text-[#0C0C0C] hover:bg-[#F5F5F5]"
              }`}
            >
              <span
                className={`font-mono text-[10px] font-semibold ${
                  active ? "text-[#CDCEFB]" : "text-[#8A05FF]"
                }`}
              >
                {bp.code}
              </span>
              <span className="mt-0.5 text-xs font-semibold leading-snug">{bp.title}</span>
            </button>
          );
        })}
      </div>

      {/* Active Infographic + Executive Explanation */}
      <div className="grid grid-cols-1 divide-y divide-[#E3E3E3] lg:grid-cols-12 lg:divide-x lg:divide-y-0">
        <div className="bg-[#FFFFFF] p-4 sm:p-6 lg:col-span-8">
          <div className="border border-[#E3E3E3] bg-[#FFFFFF]">
            <ConceptSvg id={current.id} />
          </div>
        </div>

        <div className="flex flex-col justify-between bg-[#F5F5F5] p-6 lg:col-span-4">
          <div>
            <p className="font-mono text-[11px] font-semibold text-[#581CCB] uppercase">
              Practice {current.code} · {current.title}
            </p>
            <h3 className="mt-2 text-base font-semibold leading-snug text-[#0C0C0C]">
              {current.headline}
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-[#4D4D4D]">{current.summary}</p>
          </div>

          <div className="mt-5 border-t border-[#E3E3E3] pt-4">
            <p className="font-mono text-[10px] font-semibold text-[#6B6B6B] uppercase">
              Key Controls
            </p>
            <ul className="mt-2 space-y-1.5 text-xs text-[#0C0C0C]">
              {current.invariants.map((inv) => (
                <li key={inv} className="flex items-start gap-2">
                  <span className="mt-1 inline-block h-1.5 w-1.5 shrink-0 bg-[#8A05FF]" />
                  <span>{inv}</span>
                </li>
              ))}
            </ul>
            <div className="mt-5 border-t border-[#E3E3E3] pt-4">
              <Link
                href={`/studio/${current.liveSlug}`}
                className="inline-flex items-center gap-1.5 font-mono text-xs font-medium text-[#0C0C0C] transition-colors hover:text-[#8A05FF]"
              >
                <span>See it in practice: {current.liveLabel}</span>
                <span aria-hidden="true">→</span>
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Handoff Bar into Readiness Assessment */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E3E3E3] bg-[#FFFFFF] px-6 py-3.5">
        <p className="font-mono text-xs text-[#4D4D4D]">
          <span className="font-semibold text-[#0C0C0C]">Step 01 starts with your workflow.</span>{" "}
          Test whether your use case needs an AI agent or standard software.
        </p>
        <Link
          href="/assessment"
          className="font-mono text-xs font-semibold text-[#581CCB] transition-colors hover:text-[#8A05FF]"
        >
          Run Step 01 Assessment →
        </Link>
      </div>
    </section>
  );
}

const SLUG_TO_CONCEPT: Record<string, ConceptDiagramId> = {
  banking: "harness",
  insurance: "context-mcp",
  telecom: "shadow-evals",
  retail: "durable-hitl",
  marketing: "triage",
};

export function UseCaseArchitectureBanner({ slug }: { slug: string }) {
  const diagramId = SLUG_TO_CONCEPT[slug] ?? "harness";
  const bp = CONCEPT_BLUEPRINTS.find((b) => b.id === diagramId) ?? CONCEPT_BLUEPRINTS[1];

  return (
    <details className="border border-[#E3E3E3] bg-[#FFFFFF]">
      <summary className="flex cursor-pointer items-center justify-between bg-[#F5F5F5] px-4 py-2.5 font-mono text-xs font-medium text-[#0C0C0C] hover:text-[#8A05FF]">
        <span>Applied Practice · {bp.title}</span>
        <span className="text-[11px] text-[#6B6B6B]">Toggle diagram</span>
      </summary>
      <div className="border-t border-[#E3E3E3] p-4">
        <ConceptSvg id={diagramId} />
      </div>
    </details>
  );
}
