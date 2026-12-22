"use client";

import { useState } from "react";
import { motion } from "motion/react";
import { Icon } from "@/components/ui/icon";
import { Button } from "@/components/ui/button";

interface BlueprintStage {
  step: string;
  label: string;
  title: string;
  detail: string;
  metric: string;
  artifact: string;
}

const BLUEPRINT_STAGES: BlueprintStage[] = [
  {
    step: "01",
    label: "Audit",
    title: "Workflow & Unit-Cost Baseline",
    detail:
      "Map real operator bottlenecks, data quality, and error tolerance before touching a model.",
    metric: "Separate AI wins from plain software",
    artifact: "Scored Use-Case Register",
  },
  {
    step: "02",
    label: "Architect",
    title: "Right-Sized Pattern Selection",
    detail:
      "Choose prompting, hybrid RAG, workflow graphs, or multi-agent systems across frontier APIs and open-weight models.",
    metric: "Model-agnostic composable patterns",
    artifact: "Reference Architecture Spec",
  },
  {
    step: "03",
    label: "Evaluate",
    title: "Golden Evals & Guardrails",
    detail:
      "Validate groundedness, latency, and policy adherence in shadow mode before live traffic.",
    metric: "Automated evals, grounding & HITL gates",
    artifact: "Automated Eval Harness",
  },
  {
    step: "04",
    label: "Ship",
    title: "Production Pipeline & Handoff",
    detail:
      "Deploy with observability, human-in-the-loop review queues, and runbooks your team owns.",
    metric: "Built to move a real P&L",
    artifact: "Production System + Runbooks",
  },
];

export function Hero() {
  const [activeStageIndex, setActiveStageIndex] = useState(0);
  const activeStage = BLUEPRINT_STAGES[activeStageIndex];

  return (
    <section
      id="hero"
      className="relative overflow-hidden border-b border-border/70 px-4 pt-28 pb-16 sm:px-6 md:pt-36 md:pb-24"
    >
      <div className="relative z-10 mx-auto grid max-w-6xl grid-cols-1 items-start gap-12 lg:grid-cols-12 lg:items-center lg:gap-10">
        {/* Left editorial column */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="flex flex-col gap-6 lg:col-span-6"
        >
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-card/90 px-3 py-1 font-sans tabular-nums text-xs font-medium text-foreground shadow-xs">
              <span aria-hidden className="render-live-dot h-2 w-2 rounded-full bg-primary" />
              AI Consultant · Architect · Builder
            </span>
            <span className="font-sans tabular-nums text-xs text-muted-foreground">
              Chennai, India · Global Remote
            </span>
          </div>

          <h1 className="text-balance font-display text-4xl leading-[1.08] font-bold tracking-tight text-foreground sm:text-5xl lg:text-[3.25rem]">
            Find where AI actually pays off.{" "}
            <span className="text-primary">Architect it right.</span> Ship it.
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Most AI pilots stall because teams pick a model before auditing the
            workflow. I work directly with clients to assess operational
            workflows, apply reusable frontier LLM and open-source engineering
            frameworks, and ship production systems backed by over a decade of
            enterprise AI delivery.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Button asChild size="lg">
              <a href="#projects">View projects</a>
            </Button>
            <Button asChild variant="outline" size="lg">
              <a href="#framework">Try solution selector</a>
            </Button>
            <a
              href="#contact"
              className="inline-flex items-center gap-1.5 px-2 py-2 text-sm font-semibold text-foreground underline-offset-4 transition-colors hover:text-primary hover:underline"
            >
              Scope a workflow
              <span aria-hidden>→</span>
            </a>
          </div>
        </motion.div>

        {/* Right rich multi-layer AI architecture schematic */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
          className="lg:col-span-6"
        >
          <div className="plum-card relative overflow-hidden rounded-2xl border border-primary/25">
            {/* Studio header bar */}
            <div className="flex items-center justify-between border-b border-border/80 bg-primary-container/40 px-5 py-3">
              <div className="flex items-center gap-2">
                <span className="flex h-6 w-6 items-center justify-center rounded-md bg-primary text-primary-foreground">
                  <Icon name="hub" size={14} />
                </span>
                <span className="font-sans tabular-nums text-[11px] font-semibold tracking-wider text-foreground uppercase">
                  AI Delivery Architecture
                </span>
              </div>
            </div>

            {/* Standard 4-Stage Architecture Diagram (static, no use-case examples) */}
            <div className="plum-banner-dots relative border-b border-border/80 bg-surface-variant/35 px-4 pt-5 pb-4 sm:px-5">
              <svg
                viewBox="0 0 440 165"
                role="img"
                aria-label="Standard four-stage AI delivery architecture from Audit to Architect, Evaluate, and Ship with a continuous HITL evaluation and guardrail bus"
                className="h-auto w-full"
              >
                <defs>
                  <linearGradient id="accentTrack" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="var(--color-primary)" />
                    <stop offset="55%" stopColor="var(--color-secondary-raw)" />
                    <stop offset="100%" stopColor="var(--color-tertiary)" />
                  </linearGradient>
                  <radialGradient id="activeHalo" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stopColor="var(--color-primary)" stopOpacity="0.26" />
                    <stop offset="100%" stopColor="var(--color-primary)" stopOpacity="0" />
                  </radialGradient>
                </defs>

                {/* Main horizontal backbone */}
                <line
                  x1="62"
                  y1="56"
                  x2="378"
                  y2="56"
                  stroke="var(--color-outline-variant)"
                  strokeWidth="2.5"
                />
                {/* Active progress line (static) */}
                <line
                  x1="62"
                  y1="56"
                  x2={62 + activeStageIndex * 105.3}
                  y2="56"
                  stroke="url(#accentTrack)"
                  strokeWidth="3"
                />

                {/* Governance & Eval Bus (Bottom Layer) */}
                <rect
                  x="28"
                  y="124"
                  width="384"
                  height="30"
                  rx="8"
                  fill="var(--color-primary-container)"
                  stroke="var(--color-primary)"
                  strokeOpacity="0.35"
                  strokeWidth="1.2"
                />
                <text
                  x="220"
                  y="137"
                  textAnchor="middle"
                  fill="var(--color-on-primary-container)"
                  fontSize="8.5"
                  fontWeight="700"
                  fontFamily="var(--font-sans)"
                  letterSpacing="0.8"
                >
                  GOVERNANCE &amp; HITL EVAL BUS
                </text>
                <text
                  x="220"
                  y="148"
                  textAnchor="middle"
                  fill="var(--color-on-primary-container)"
                  fontSize="8"
                  fontFamily="var(--font-sans)"
                  opacity="0.9"
                >
                  Composable Workflows · Automated Evals · Grounding · HITL Governance
                </text>

                {/* Static feedback loop conduits */}
                <path
                  d="M 273 82 C 273 112, 167 112, 167 82"
                  fill="none"
                  stroke="var(--color-primary)"
                  strokeWidth="1.5"
                  strokeDasharray="4 4"
                  opacity="0.75"
                />
                <line
                  x1="273"
                  y1="82"
                  x2="273"
                  y2="124"
                  stroke="var(--color-primary)"
                  strokeWidth="1.2"
                  strokeDasharray="3 3"
                  opacity="0.6"
                />
                <line
                  x1="378"
                  y1="82"
                  x2="378"
                  y2="124"
                  stroke="var(--color-tertiary)"
                  strokeWidth="1.2"
                  strokeDasharray="3 3"
                  opacity="0.6"
                />

                {/* 4 Interactive Pipeline Nodes */}
                {BLUEPRINT_STAGES.map((stage, idx) => {
                  const cx = 62 + idx * 105.3;
                  const isActive = idx === activeStageIndex;
                  const isCompleted = idx < activeStageIndex;
                  return (
                    <g
                      key={stage.step}
                      onClick={() => setActiveStageIndex(idx)}
                      className="cursor-pointer"
                    >
                      {isActive && (
                        <circle cx={cx} cy="56" r="34" fill="url(#activeHalo)" />
                      )}
                      <circle
                        cx={cx}
                        cy="56"
                        r={isActive ? 24 : 20}
                        fill={
                          isActive
                            ? "var(--color-primary)"
                            : isCompleted
                              ? "var(--color-primary-container)"
                              : "var(--color-card)"
                        }
                        stroke={
                          isActive || isCompleted
                            ? "var(--color-primary)"
                            : "var(--color-outline-variant)"
                        }
                        strokeWidth={isActive ? 2.5 : 1.5}
                      />
                      <text
                        x={cx}
                        y="60"
                        textAnchor="middle"
                        fill={
                          isActive
                            ? "var(--color-on-primary)"
                            : isCompleted
                              ? "var(--color-on-primary-container)"
                              : "var(--color-foreground)"
                        }
                        fontSize="12"
                        fontWeight="700"
                        fontFamily="var(--font-sans)"
                      >
                        {stage.step}
                      </text>
                      <text
                        x={cx}
                        y="24"
                        textAnchor="middle"
                        fill={
                          isActive
                            ? "var(--color-foreground)"
                            : "var(--color-muted-foreground)"
                        }
                        fontSize="10.5"
                        fontWeight={isActive ? "700" : "600"}
                        fontFamily="var(--font-sans)"
                      >
                        {stage.label}
                      </text>
                    </g>
                  );
                })}
              </svg>

              {/* Accessible stage selector tabs */}
              <div
                className="mt-3 grid grid-cols-4 gap-1.5"
                role="tablist"
                aria-label="Delivery stages"
              >
                {BLUEPRINT_STAGES.map((stage, idx) => {
                  const isActive = idx === activeStageIndex;
                  return (
                    <button
                      key={stage.step}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      onClick={() => setActiveStageIndex(idx)}
                      className={`rounded-lg border px-2 py-1.5 text-center font-sans tabular-nums text-[11px] font-medium transition-colors ${
                        isActive
                          ? "border-primary bg-primary text-primary-foreground shadow-xs"
                          : "border-border bg-card text-foreground hover:border-primary/50 hover:bg-primary-container/40"
                      }`}
                    >
                      {stage.step} {stage.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Active stage specification readout */}
            <div className="flex flex-col gap-3 p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-sans tabular-nums text-xs font-semibold text-primary">
                  STAGE {activeStage.step} · {activeStage.label.toUpperCase()}
                </span>
                <span className="rounded-md border border-primary/25 bg-primary-container/60 px-2.5 py-0.5 font-sans tabular-nums text-[11px] font-medium text-on-primary-container">
                  Output: {activeStage.artifact}
                </span>
              </div>
              <h2 className="font-display text-lg font-bold text-foreground">
                {activeStage.title}
              </h2>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {activeStage.detail}
              </p>
              <div className="mt-1 flex items-center gap-2 rounded-lg border border-primary/20 bg-primary-container/35 px-3 py-2 font-sans tabular-nums text-xs font-medium text-foreground">
                <Icon name="verified" size={16} className="shrink-0 text-primary" />
                <span>{activeStage.metric}</span>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
