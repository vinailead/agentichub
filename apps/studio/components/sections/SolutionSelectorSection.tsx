"use client";

import { useState } from "react";
import { motion } from "motion/react";
import { Icon } from "@/components/ui/icon";
import { SectionHeading } from "@/components/SectionHeading";
import { SOLUTION_PATTERNS, type FlowNode } from "@/data/consulting";

interface PatternTelemetry {
  latency: string;
  cost: string;
  oversight: string;
  complexityScore: number; // 1 to 4
}

const PATTERN_TELEMETRY: Record<string, PatternTelemetry> = {
  "support-triage": {
    latency: "Fast (<1s)",
    cost: "Low (Small Model)",
    oversight: "Escalation Rules",
    complexityScore: 2,
  },
  "knowledge-qa": {
    latency: "Moderate (1–2s)",
    cost: "Low–Medium",
    oversight: "Citation Grounding",
    complexityScore: 3,
  },
  "document-qa": {
    latency: "Async / Batch",
    cost: "Scoped per Doc",
    oversight: "100-Pt QA Rubric",
    complexityScore: 4,
  },
  "regulated-copilot": {
    latency: "Real-Time (<2s)",
    cost: "Medium",
    oversight: "Human Approval Gate",
    complexityScore: 3,
  },
  "rule-based-ops": {
    latency: "Instant (<50ms)",
    cost: "Zero LLM Spend",
    oversight: "100% Deterministic",
    complexityScore: 1,
  },
};

function nodeTone(role: FlowNode["role"]): string {
  switch (role) {
    case "input":
      return "border-border bg-card text-foreground";
    case "process":
      return "border-primary/45 bg-primary-container text-on-primary-container";
    case "gate":
      return "border-secondary-raw/45 bg-secondary-container text-on-secondary-container";
    case "output":
      return "border-primary bg-primary text-primary-foreground shadow-sm";
  }
}

function roleIcon(role: FlowNode["role"]): string {
  switch (role) {
    case "input":
      return "input";
    case "process":
      return "memory";
    case "gate":
      return "verified_user";
    case "output":
      return "bolt";
  }
}

function roleLabel(role: FlowNode["role"]): string {
  switch (role) {
    case "input":
      return "INPUT";
    case "process":
      return "MODEL / LOGIC";
    case "gate":
      return "VERIFY / GATE";
    case "output":
      return "OUTCOME";
  }
}

export function SolutionSelectorSection() {
  const [selectedId, setSelectedId] = useState(SOLUTION_PATTERNS[0].id);
  const active =
    SOLUTION_PATTERNS.find((pattern) => pattern.id === selectedId) ??
    SOLUTION_PATTERNS[0];
  const telemetry = PATTERN_TELEMETRY[active.id] ?? PATTERN_TELEMETRY["support-triage"];

  return (
    <section
      id="framework"
      className="border-b border-border/70 py-16 md:py-20"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="mb-8 flex flex-col gap-3">
          <SectionHeading icon="account_tree" className="mb-1">
            Choosing the Right AI Pattern
          </SectionHeading>
          <p className="max-w-2xl text-base leading-relaxed text-muted-foreground">
            Good AI architecture is mostly knowing what <em>not</em> to build.
            Select a business scenario below to inspect the recommended flow,
            operational profile, why heavier patterns are avoided, and the
            pre-launch eval gate.
          </p>
        </div>

        {/* Scenario selector pills */}
        <div
          role="tablist"
          aria-label="Business problem scenarios"
          className="mb-6 flex flex-wrap gap-2"
        >
          {SOLUTION_PATTERNS.map((pattern) => {
            const isSelected = pattern.id === active.id;
            return (
              <button
                key={pattern.id}
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => setSelectedId(pattern.id)}
                className={`rounded-full border px-4 py-2 text-sm font-medium transition-all ${
                  isSelected
                    ? "border-primary bg-primary text-primary-foreground shadow-sm"
                    : "border-border bg-card/90 text-foreground hover:border-primary/50 hover:bg-primary-container/40"
                }`}
              >
                {pattern.shortLabel}
              </button>
            );
          })}
        </div>

        {/* Interactive architectural decision card */}
        <motion.div
          key={active.id}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: "easeOut" }}
          role="tabpanel"
          aria-label={active.scenario}
          className="plum-card overflow-hidden rounded-2xl border border-primary/25"
        >
          {/* Top header + Complexity Meter */}
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border/80 bg-primary-container/25 px-6 py-5">
            <div className="flex flex-col gap-1">
              <span className="font-sans tabular-nums text-xs font-medium tracking-wider text-primary uppercase">
                Scenario · {active.scenario}
              </span>
              <h3 className="font-display text-xl font-bold tracking-tight text-foreground sm:text-2xl">
                {active.recommendedPattern}
              </h3>
            </div>
            <div className="flex items-center gap-3 rounded-xl border border-border bg-card px-3.5 py-2">
              <span className="font-sans tabular-nums text-[11px] font-medium text-muted-foreground uppercase">
                Complexity: {active.complexity}
              </span>
              <div className="flex gap-1" aria-hidden="true">
                {[1, 2, 3, 4].map((level) => (
                  <span
                    key={level}
                    className={`h-2 w-4 rounded-sm ${
                      level <= telemetry.complexityScore
                        ? "bg-primary"
                        : "bg-border"
                    }`}
                  />
                ))}
              </div>
            </div>
          </div>

          {/* Rich visual architecture flow diagram */}
          <div className="plum-banner-dots border-b border-border/80 bg-surface-variant/35 px-6 py-7">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <p className="font-sans tabular-nums text-[11px] font-semibold tracking-wider text-foreground uppercase">
                Reference Execution Flow
              </p>
              <div className="flex flex-wrap gap-2 font-sans tabular-nums text-[11px]">
                <span className="rounded-md border border-border bg-card px-2 py-0.5 text-foreground">
                  Latency: {telemetry.latency}
                </span>
                <span className="rounded-md border border-border bg-card px-2 py-0.5 text-foreground">
                  Cost: {telemetry.cost}
                </span>
                <span className="rounded-md border border-primary/30 bg-primary-container/60 px-2 py-0.5 text-on-primary-container">
                  Control: {telemetry.oversight}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 items-center gap-3 md:grid-cols-4">
              {active.nodes.map((node, index) => (
                <div key={node.label} className="flex items-center gap-2">
                  <div
                    className={`flex flex-1 flex-col gap-2 rounded-xl border p-4 transition-transform ${nodeTone(node.role)}`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-sans tabular-nums text-[10px] font-semibold tracking-wider opacity-80">
                        0{index + 1} · {roleLabel(node.role)}
                      </span>
                      <Icon name={roleIcon(node.role)} size={16} className="opacity-85" />
                    </div>
                    <span className="text-sm font-semibold leading-snug">
                      {node.label}
                    </span>
                  </div>
                  {index < active.nodes.length - 1 && (
                    <svg
                      viewBox="0 0 28 16"
                      className="hidden h-4 w-7 shrink-0 md:block"
                      aria-hidden="true"
                    >
                      <line
                        x1="0"
                        y1="8"
                        x2="20"
                        y2="8"
                        stroke="var(--color-primary)"
                        strokeWidth="2"
                      />
                      <polyline
                        points="16,3 23,8 16,13"
                        fill="none"
                        stroke="var(--color-primary)"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Rationale + Anti-Overengineering + Evals */}
          <div className="grid grid-cols-1 divide-y divide-border/80 lg:grid-cols-3 lg:divide-x lg:divide-y-0">
            <div className="p-6">
              <div className="mb-2 flex items-center gap-2 font-sans tabular-nums text-xs font-semibold tracking-wider text-foreground uppercase">
                <Icon name="check_circle" size={16} className="text-primary" />
                Architecture Rationale
              </div>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {active.summary}
              </p>
            </div>

            <div className="p-6">
              <div className="mb-2 flex items-center gap-2 font-sans tabular-nums text-xs font-semibold tracking-wider text-foreground uppercase">
                <Icon name="block" size={16} className="text-secondary-raw" />
                Why Not Something Heavier?
              </div>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {active.whyNotHeavier}
              </p>
            </div>

            <div className="flex flex-col justify-between gap-4 p-6">
              <div>
                <div className="mb-2 flex items-center gap-2 font-sans tabular-nums text-xs font-semibold tracking-wider text-foreground uppercase">
                  <Icon name="fact_check" size={16} className="text-tertiary" />
                  Pre-Launch Eval Gate
                </div>
                <p className="text-sm leading-relaxed text-muted-foreground">
                  {active.evalFocus}
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {active.standardsRef.map((ref) => (
                  <span
                    key={ref}
                    className="rounded-md border border-primary/30 bg-primary-container/55 px-2 py-0.5 font-sans tabular-nums text-[11px] font-medium text-on-primary-container"
                  >
                    {ref}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
