"use client";

import { useState, useId, useEffect, type KeyboardEvent } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Icon } from "@/components/ui/icon";
import { SectionHeading } from "@/components/SectionHeading";
import type { BenchmarkReport } from "@/lib/benchmarks";
import {
  ADLC_TEMPLATES,
  WORKFLOW_TRIGGERS,
  TEMPLATE_DOMAINS,
  type AdlcTemplate,
  type WorkflowTrigger,
  type TemplateDomain,
} from "@/data/adlc-templates";
import bankingReportData from "@/data/benchmarks/banking.json";
import telecomReportData from "@/data/benchmarks/telecom.json";
import insuranceReportData from "@/data/benchmarks/insurance.json";
import retailReportData from "@/data/benchmarks/retail.json";
import marketingReportData from "@/data/benchmarks/marketing.json";
import domainPacksData from "@/data/benchmarks/domain_packs.json";
import track0Data from "@/data/benchmarks/track0_baselines.json";

interface Track0BaselineSummary {
  total_cases: number;
  elapsed_ms: number;
  injections_blocked: number;
  injections_total: number;
  pii_redacted_cases: number;
  zero_llm_handled_pct: number;
  needs_ai_semantic_pct: number;
}

const TRACK0_MAP = track0Data as unknown as Record<string, Track0BaselineSummary>;

interface DomainPackManifestSummary {
  pack_id: string;
  problem_statement: string;
  what_it_solves: string;
  policy_summary: string;
  root_cause_diagnosis?: string;
  data_provenance?: string;
  ui_route?: string | null;
}

const REPORTS: Record<string, BenchmarkReport> = {
  banking: bankingReportData as unknown as BenchmarkReport,
  telecom: telecomReportData as unknown as BenchmarkReport,
  insurance: insuranceReportData as unknown as BenchmarkReport,
  retail: retailReportData as unknown as BenchmarkReport,
  marketing: marketingReportData as unknown as BenchmarkReport,
};

const MANIFEST_MAP = new Map<string, DomainPackManifestSummary>(
  ((domainPacksData as unknown as { manifests: DomainPackManifestSummary[] }).manifests ?? []).map(
    (m) => [m.pack_id, m],
  ),
);

const TRACK_LABELS: Record<string, string> = {
  open_weight: "Track A: Open-Weight",
  frontier: "Track B: Frontier API",
  tiered_hybrid: "Track C: Tiered Hybrid",
};

type DrawerTabId = "scorecard" | "rsi" | "sdd" | "traces";

const VIEW_TABS: { id: DrawerTabId; label: string; icon: string }[] = [
  { id: "scorecard", label: "3-Way Scorecard", icon: "analytics" },
  { id: "rsi", label: "Governed RSI Loop", icon: "autorenew" },
  { id: "sdd", label: "SDD & ADLC Spec", icon: "description" },
  { id: "traces", label: "OTel Trace Replay", icon: "timeline" },
];

const WORKBENCH_WEB_URL =
  process.env.NEXT_PUBLIC_SENTINEL_WEB_URL ?? "http://localhost:3001";

function triggerIcon(trigger: WorkflowTrigger): string {
  switch (trigger) {
    case "cron":
      return "schedule";
    case "event":
      return "bolt";
    case "webhook":
      return "webhook";
    case "batch":
      return "layers";
  }
}

export function BenchmarkShowcaseSection() {
  const [triggerFilter, setTriggerFilter] = useState<WorkflowTrigger | "all">("all");
  const [domainFilter, setDomainFilter] = useState<TemplateDomain | "all">("all");
  const [activeTemplateId, setActiveTemplateId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<DrawerTabId>("scorecard");
  const [activeSddFile, setActiveSddFile] = useState<string>("problem.md");
  const [activeTraceIdx, setActiveTraceIdx] = useState<number>(0);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const uid = useId();

  const filteredTemplates = ADLC_TEMPLATES.filter((t) => {
    const matchesTrigger = triggerFilter === "all" || t.trigger === triggerFilter;
    const matchesDomain = domainFilter === "all" || t.domain === domainFilter;
    return matchesTrigger && matchesDomain;
  });

  const activeTemplate: AdlcTemplate | null =
    ADLC_TEMPLATES.find((t) => t.id === activeTemplateId) ?? null;

  const activeReport = activeTemplate?.benchmarkPackId
    ? REPORTS[activeTemplate.benchmarkPackId]
    : null;
  const activeManifest = activeTemplate?.benchmarkPackId
    ? MANIFEST_MAP.get(activeTemplate.benchmarkPackId)
    : undefined;
  const activeTrack0 = activeTemplate?.benchmarkPackId
    ? TRACK0_MAP[activeTemplate.benchmarkPackId]
    : undefined;

  const sddFiles = Object.keys(activeReport?.sdd_artifacts ?? {});
  const selectedSddKey = sddFiles.includes(activeSddFile)
    ? activeSddFile
    : (sddFiles[0] ?? "");
  const selectedTrace =
    activeReport?.sample_traces[activeTraceIdx] ?? activeReport?.sample_traces[0];

  useEffect(() => {
    if (!activeTemplateId) return;
    const onKeyDown = (e: globalThis.KeyboardEvent) => {
      if (e.key === "Escape") {
        setActiveTemplateId(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [activeTemplateId]);

  const handleOpenTemplate = (template: AdlcTemplate) => {
    setActiveTemplateId(template.id);
    setActiveTab("scorecard");
    setActiveTraceIdx(0);
    setActiveSddFile("problem.md");
  };

  const handleCopyPrompt = async (template: AdlcTemplate) => {
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(template.agentPrompt);
      }
      setCopiedId(template.id);
      window.setTimeout(() => {
        setCopiedId((current) => (current === template.id ? null : current));
      }, 2000);
    } catch {
      setCopiedId(template.id);
    }
  };

  const handleTabKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    const idx = VIEW_TABS.findIndex((t) => t.id === activeTab);
    if (e.key === "ArrowRight") {
      e.preventDefault();
      setActiveTab(VIEW_TABS[(idx + 1) % VIEW_TABS.length].id);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      setActiveTab(VIEW_TABS[(idx - 1 + VIEW_TABS.length) % VIEW_TABS.length].id);
    }
  };

  return (
    <section id="benchmarks" className="border-b border-border/70 py-16 md:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="mb-8 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-border bg-card px-2.5 py-0.5 text-xs font-medium text-muted-foreground">
              <span
                aria-hidden="true"
                className="render-live-dot h-1.5 w-1.5 rounded-full bg-primary"
              />
              Reusable Agent Workflow Templates
            </div>
            <SectionHeading icon="hub" className="mb-2">
              Live ADLC Hub
            </SectionHeading>
            <p className="max-w-2xl text-base leading-relaxed text-muted-foreground">
              Deployable blueprints for self-orchestrating agent workflows — cron
              schedules, event queues, multi-agent pipelines, and zero-LLM gates.
              Filter by trigger or domain, inspect live benchmark proof, or copy the
              agent prompt directly.
            </p>
          </div>
          <a
            href={`${WORKBENCH_WEB_URL}/benchmarks`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-medium text-foreground transition-colors hover:border-primary/50 hover:text-primary"
          >
            <span>Open Live Benchmarks Lab</span>
            <Icon name="arrow_outward" size={14} aria-hidden="true" />
          </a>
        </div>

        {/* Render-style dual filter bar */}
        <div className="mb-8 flex flex-col gap-3 border-y border-border/70 py-4">
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filter by workflow trigger">
            <span className="mr-1 text-xs font-medium text-muted-foreground uppercase tracking-wider">
              Trigger
            </span>
            {WORKFLOW_TRIGGERS.map((item) => {
              const selected = triggerFilter === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => setTriggerFilter(item.id)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                    selected
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-card text-muted-foreground hover:border-foreground/30 hover:text-foreground"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filter by domain">
            <span className="mr-1 text-xs font-medium text-muted-foreground uppercase tracking-wider">
              Domain
            </span>
            {TEMPLATE_DOMAINS.map((item) => {
              const selected = domainFilter === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => setDomainFilter(item.id)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                    selected
                      ? "border-foreground bg-foreground text-background"
                      : "border-border bg-card text-muted-foreground hover:border-foreground/30 hover:text-foreground"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* 3-Column Blueprint Template Gallery */}
        {filteredTemplates.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-border bg-card/60 px-6 py-12 text-center">
            <p className="text-sm text-muted-foreground">
              No workflow templates match that trigger and domain combination.
            </p>
            <button
              type="button"
              onClick={() => {
                setTriggerFilter("all");
                setDomainFilter("all");
              }}
              className="mt-3 text-xs font-medium text-primary underline underline-offset-4"
            >
              Reset filters
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {filteredTemplates.map((template, idx) => {
              const report = template.benchmarkPackId
                ? REPORTS[template.benchmarkPackId]
                : null;
              const isCopied = copiedId === template.id;

              return (
                <motion.article
                  key={template.id}
                  layout
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{
                    duration: 0.3,
                    delay: idx * 0.03,
                    ease: [0.22, 1, 0.36, 1],
                  }}
                  className="plum-card flex flex-col justify-between rounded-2xl border border-border p-5"
                >
                  <div>
                    {/* Top meta row */}
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-muted text-foreground">
                        <Icon name={template.icon} size={18} />
                      </span>
                      <span className="inline-flex items-center gap-1 rounded-full border border-border bg-background px-2.5 py-0.5 text-[11px] font-medium text-foreground tabular-nums">
                        <Icon name={triggerIcon(template.trigger)} size={12} className="text-primary" />
                        {template.triggerLabel}
                      </span>
                    </div>

                    <h3 className="font-display text-lg font-medium tracking-tight text-foreground">
                      {template.title}
                    </h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
                      {template.summary}
                    </p>

                    {/* Compact self-orchestration node strip */}
                    <div
                      className="mt-4 flex flex-wrap items-center gap-1 text-[11px] text-muted-foreground"
                      aria-label="Workflow orchestration steps"
                    >
                      {template.orchestration.map((step, i) => (
                        <span key={step} className="inline-flex items-center gap-1">
                          <span className="rounded border border-border/80 bg-background px-1.5 py-0.5 font-medium text-foreground">
                            {step}
                          </span>
                          {i < template.orchestration.length - 1 && (
                            <span aria-hidden="true" className="text-muted-foreground/60">
                              →
                            </span>
                          )}
                        </span>
                      ))}
                    </div>

                    {/* Proof / schedule metrics */}
                    <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-border/60 pt-3 text-xs tabular-nums">
                      {report ? (
                        <>
                          <span className="font-medium text-primary">
                            Cost −{report.recommendation.cost_savings_vs_frontier_pct}%
                          </span>
                          <span className="text-muted-foreground">
                            F1 {report.recommendation.intelligence_retention_vs_frontier_pct}%
                          </span>
                          <span className="text-muted-foreground">0.0% PII leak</span>
                        </>
                      ) : (
                        <>
                          <span className="font-medium text-primary">Self-orchestrating</span>
                          {template.schedule && (
                            <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[11px] text-foreground">
                              {template.schedule}
                            </code>
                          )}
                        </>
                      )}
                    </div>
                  </div>

                  {/* Card actions */}
                  <div className="mt-5 flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleOpenTemplate(template)}
                      className="flex-1 rounded-lg bg-foreground px-3 py-2 text-xs font-medium text-background transition-opacity hover:opacity-90"
                    >
                      Inspect Blueprint
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCopyPrompt(template)}
                      className="inline-flex items-center gap-1 rounded-lg border border-border bg-background px-3 py-2 text-xs font-medium text-foreground transition-colors hover:border-primary/50 hover:text-primary"
                    >
                      <Icon name={isCopied ? "check" : "content_copy"} size={14} />
                      <span>{isCopied ? "Copied" : "Prompt"}</span>
                    </button>
                  </div>
                </motion.article>
              );
            })}
          </div>
        )}
      </div>

      {/* Slide-over Blueprint Inspector Drawer */}
      <AnimatePresence>
        {activeTemplate && (
          <div
            className="fixed inset-0 z-50 flex justify-end"
            role="dialog"
            aria-modal="true"
            aria-labelledby={`${uid}-drawer-title`}
          >
            {/* Backdrop */}
            <motion.button
              type="button"
              aria-label="Close blueprint inspector"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setActiveTemplateId(null)}
              className="fixed inset-0 bg-background/75 backdrop-blur-xs"
            />

            {/* Drawer panel */}
            <motion.div
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", stiffness: 360, damping: 36 }}
              className="relative z-10 flex h-full w-full max-w-4xl flex-col overflow-y-auto border-l border-border bg-background shadow-2xl"
            >
              {/* Drawer Header */}
              <div className="sticky top-0 z-20 flex items-start justify-between gap-4 border-b border-border bg-background/95 px-6 py-5 backdrop-blur-md">
                <div>
                  <div className="mb-1.5 flex flex-wrap items-center gap-2 text-xs tabular-nums">
                    <span className="rounded-full border border-border bg-card px-2.5 py-0.5 font-medium text-foreground">
                      {activeTemplate.domainLabel}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-full border border-primary/30 bg-card px-2.5 py-0.5 font-medium text-primary">
                      <Icon name={triggerIcon(activeTemplate.trigger)} size={12} />
                      {activeTemplate.triggerLabel}
                    </span>
                    {activeTemplate.schedule && (
                      <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[11px] text-foreground">
                        cron: {activeTemplate.schedule}
                      </code>
                    )}
                  </div>
                  <h3
                    id={`${uid}-drawer-title`}
                    className="font-display text-xl font-medium tracking-tight text-foreground sm:text-2xl"
                  >
                    {activeTemplate.title}
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setActiveTemplateId(null)}
                  aria-label="Close drawer"
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-card text-foreground transition-colors hover:border-foreground/40"
                >
                  <Icon name="close" size={18} />
                </button>
              </div>

              {/* Drawer Body */}
              <div className="flex flex-col gap-6 p-6">
                <p className="text-sm leading-relaxed text-muted-foreground sm:text-base">
                  {activeTemplate.summary}
                </p>

                {/* Action strip */}
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleCopyPrompt(activeTemplate)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-opacity hover:opacity-90"
                  >
                    <Icon
                      name={copiedId === activeTemplate.id ? "check" : "content_copy"}
                      size={14}
                    />
                    <span>
                      {copiedId === activeTemplate.id
                        ? "Agent Prompt Copied"
                        : "Copy Agent Prompt"}
                    </span>
                  </button>

                  {activeTemplate.workbenchRoute && activeTemplate.workbenchLabel && (
                    <a
                      href={`${WORKBENCH_WEB_URL}${activeTemplate.workbenchRoute}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-medium text-foreground transition-colors hover:border-primary/50 hover:text-primary"
                    >
                      <span>{activeTemplate.workbenchLabel}</span>
                      <Icon name="arrow_outward" size={14} aria-hidden="true" />
                    </a>
                  )}
                </div>

                {/* Orchestration flow */}
                <div className="rounded-2xl border border-border bg-card p-5">
                  <p className="mb-3 text-xs font-medium text-muted-foreground uppercase tracking-wider">
                    Orchestration Pipeline
                  </p>
                  <div className="flex flex-wrap items-center gap-2">
                    {activeTemplate.orchestration.map((step, i) => (
                      <div key={step} className="flex items-center gap-2">
                        <span className="rounded-lg border border-border bg-background px-3 py-1.5 text-xs font-medium text-foreground">
                          <span className="mr-1.5 text-primary tabular-nums">
                            0{i + 1}
                          </span>
                          {step}
                        </span>
                        {i < activeTemplate.orchestration.length - 1 && (
                          <span aria-hidden="true" className="text-muted-foreground">
                            →
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Copyable Coding-Agent Prompt */}
                <div className="rounded-2xl border border-border bg-card p-5">
                  <p className="mb-2 text-xs font-medium text-muted-foreground uppercase tracking-wider">
                    Reusable Agent Blueprint Prompt
                  </p>
                  <pre className="overflow-x-auto rounded-xl border border-border bg-background p-4 font-mono text-xs leading-relaxed text-foreground whitespace-pre-wrap">
                    {activeTemplate.agentPrompt}
                  </pre>
                </div>

                {/* Live Benchmark Evidence (for benchmark-backed domain packs) */}
                {activeReport && (
                  <div className="space-y-4 border-t border-border pt-6">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <p className="text-xs font-medium text-primary uppercase tracking-wider">
                          Empirical Benchmark Proof
                        </p>
                        <h4 className="font-display text-lg font-medium text-foreground">
                          {activeReport.pack_name}
                        </h4>
                        <p className="mt-1 text-xs text-muted-foreground tabular-nums">
                          {activeReport.dataset_summary.total_cases} cases (
                          {activeReport.dataset_summary.public_baseline_cases} public +{" "}
                          {activeReport.dataset_summary.chaos_adversarial_cases} Chaos) ·{" "}
                          Mode: {activeReport.execution_mode}
                        </p>
                      </div>
                      <div className="flex gap-2 text-center tabular-nums">
                        <div className="rounded-xl border border-border bg-card px-3 py-1.5">
                          <div className="text-sm font-semibold text-primary">
                            {activeReport.recommendation.cost_savings_vs_frontier_pct}%
                          </div>
                          <div className="text-[10px] text-muted-foreground uppercase">
                            Saved
                          </div>
                        </div>
                        <div className="rounded-xl border border-border bg-card px-3 py-1.5">
                          <div className="text-sm font-semibold text-foreground">
                            {activeReport.recommendation.intelligence_retention_vs_frontier_pct}%
                          </div>
                          <div className="text-[10px] text-muted-foreground uppercase">
                            F1 Kept
                          </div>
                        </div>
                      </div>
                    </div>

                    {activeManifest?.root_cause_diagnosis && (
                      <p className="rounded-xl border border-border bg-card px-4 py-3 text-xs leading-relaxed text-muted-foreground">
                        <strong className="font-medium text-foreground">
                          What&apos;s Broken First:
                        </strong>{" "}
                        {activeManifest.root_cause_diagnosis}
                      </p>
                    )}

                    {/* 4 Deep Tabs */}
                    <div
                      role="tablist"
                      aria-label="Blueprint benchmark views"
                      onKeyDown={handleTabKeyDown}
                      className="flex gap-1 overflow-x-auto border-b border-border"
                    >
                      {VIEW_TABS.map((tab) => {
                        const isSelected = tab.id === activeTab;
                        return (
                          <button
                            key={tab.id}
                            id={`${uid}-tab-${tab.id}`}
                            type="button"
                            role="tab"
                            aria-selected={isSelected}
                            onClick={() => setActiveTab(tab.id)}
                            className={`relative flex shrink-0 items-center gap-2 px-3.5 py-2.5 text-xs font-medium transition-colors ${
                              isSelected
                                ? "text-primary after:absolute after:inset-x-0 after:bottom-0 after:border-b-2 after:border-primary"
                                : "text-muted-foreground hover:text-foreground"
                            }`}
                          >
                            <Icon name={tab.icon} size={15} />
                            <span>{tab.label}</span>
                          </button>
                        );
                      })}
                    </div>

                    {/* Panel 1: 3-Way Scorecard */}
                    <div
                      role="tabpanel"
                      aria-labelledby={`${uid}-tab-scorecard`}
                      hidden={activeTab !== "scorecard"}
                    >
                      {activeTrack0 && (
                        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border bg-card px-4 py-2.5 text-xs tabular-nums">
                          <span className="font-medium text-foreground">
                            Track 0 · Zero-LLM Gate ($0.00 / {activeTrack0.elapsed_ms.toFixed(1)} ms)
                          </span>
                          <span className="text-muted-foreground">
                            Code handles{" "}
                            <strong className="text-foreground">
                              {activeTrack0.zero_llm_handled_pct.toFixed(1)}%
                            </strong>{" "}
                            · Injections blocked{" "}
                            <strong className="text-foreground">
                              {activeTrack0.injections_blocked}/{activeTrack0.injections_total}
                            </strong>
                          </span>
                        </div>
                      )}
                      <div className="overflow-x-auto rounded-xl border border-border bg-card">
                        <table className="w-full border-collapse text-left text-xs tabular-nums">
                          <thead className="bg-muted text-[11px] text-muted-foreground uppercase">
                            <tr>
                              <th scope="col" className="px-3.5 py-2.5">Track</th>
                              <th scope="col" className="px-3.5 py-2.5">Macro-F1</th>
                              <th scope="col" className="px-3.5 py-2.5">Accuracy</th>
                              <th scope="col" className="px-3.5 py-2.5">$/1M Tx</th>
                              <th scope="col" className="px-3.5 py-2.5">P95 ms</th>
                              <th scope="col" className="px-3.5 py-2.5">PII Leak</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-border/70">
                            {activeReport.tracks.map((sc) => (
                              <tr
                                key={sc.track}
                                className={sc.track === "tiered_hybrid" ? "bg-muted/50" : undefined}
                              >
                                <th scope="row" className="px-3.5 py-3 font-medium text-foreground whitespace-nowrap">
                                  <div>{TRACK_LABELS[sc.track] ?? sc.track}</div>
                                  <div className="text-[11px] font-normal text-muted-foreground">
                                    {sc.model_stack}
                                  </div>
                                </th>
                                <td className="px-3.5 py-3 font-semibold text-foreground">
                                  {sc.macro_f1.toFixed(3)}
                                </td>
                                <td className="px-3.5 py-3">
                                  {(sc.accuracy * 100).toFixed(1)}%
                                </td>
                                <td className="px-3.5 py-3 font-semibold text-primary">
                                  ${Math.round(sc.cost_per_1m_monthly_tx_usd).toLocaleString()}
                                </td>
                                <td className="px-3.5 py-3">
                                  {Math.round(sc.latency_p95_ms)} ms
                                </td>
                                <td className="px-3.5 py-3">
                                  {sc.pii_leakage_rate_pct.toFixed(1)}%
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Panel 2: Governed RSI */}
                    <div
                      role="tabpanel"
                      aria-labelledby={`${uid}-tab-rsi`}
                      hidden={activeTab !== "rsi"}
                    >
                      {activeReport.rsi_lineage ? (
                        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                          {activeReport.rsi_lineage.generations.map((gen) => (
                            <div
                              key={gen.generation}
                              className={`rounded-xl border p-4 text-xs ${
                                gen.generation === activeReport.rsi_lineage?.champion_generation
                                  ? "border-primary bg-card"
                                  : "border-border bg-card"
                              }`}
                            >
                              <div className="mb-2 flex items-center justify-between">
                                <span className="font-medium text-foreground">
                                  Gen {gen.generation}
                                </span>
                                <span className="rounded-full bg-muted px-2 py-0.5 text-[10px] font-medium text-foreground">
                                  {gen.promoted ? "Promoted" : "Rejected"}
                                </span>
                              </div>
                              <div className="grid grid-cols-2 gap-2 tabular-nums text-muted-foreground">
                                <div>
                                  F1{" "}
                                  <strong className="text-foreground">
                                    {gen.scorecard.macro_f1.toFixed(3)}
                                  </strong>
                                </div>
                                <div>
                                  Esc{" "}
                                  <strong className="text-foreground">
                                    {gen.scorecard.frontier_escalation_rate_pct.toFixed(1)}%
                                  </strong>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-muted-foreground">
                          No RSI lineage attached to this benchmark export.
                        </p>
                      )}
                    </div>

                    {/* Panel 3: SDD & ADLC Spec */}
                    <div
                      role="tabpanel"
                      aria-labelledby={`${uid}-tab-sdd`}
                      hidden={activeTab !== "sdd"}
                    >
                      <div className="mb-3 flex flex-wrap gap-2">
                        {sddFiles.map((file) => (
                          <button
                            key={file}
                            type="button"
                            onClick={() => setActiveSddFile(file)}
                            className={`rounded-lg border px-2.5 py-1 text-xs transition-colors ${
                              file === selectedSddKey
                                ? "border-primary bg-primary text-primary-foreground"
                                : "border-border bg-card text-muted-foreground hover:text-foreground"
                            }`}
                          >
                            {file}
                          </button>
                        ))}
                      </div>
                      <pre className="max-h-[340px] overflow-auto rounded-xl border border-border bg-card p-4 font-mono text-xs leading-relaxed text-foreground whitespace-pre-wrap">
                        {activeReport.sdd_artifacts?.[selectedSddKey] ?? "No SDD artifact exported."}
                      </pre>
                    </div>

                    {/* Panel 4: OTel Trace Replay */}
                    <div
                      role="tabpanel"
                      aria-labelledby={`${uid}-tab-traces`}
                      hidden={activeTab !== "traces"}
                    >
                      <div className="mb-3 flex flex-wrap gap-2">
                        {activeReport.sample_traces.map((tr, idx) => (
                          <button
                            key={tr.trace_id}
                            type="button"
                            onClick={() => setActiveTraceIdx(idx)}
                            className={`rounded-lg border px-2.5 py-1 text-xs tabular-nums transition-colors ${
                              idx === activeTraceIdx
                                ? "border-primary bg-primary text-primary-foreground"
                                : "border-border bg-card text-muted-foreground hover:text-foreground"
                            }`}
                          >
                            {tr.thread_id}
                          </button>
                        ))}
                      </div>
                      {selectedTrace && (
                        <div className="space-y-2 text-xs tabular-nums">
                          <div className="flex flex-wrap gap-3 text-muted-foreground">
                            <span>trace_id: {selectedTrace.trace_id.slice(0, 12)}</span>
                            <span>track: {selectedTrace.track}</span>
                            <span>cost: ${selectedTrace.total_cost_usd.toFixed(6)}</span>
                          </div>
                          <ol className="space-y-1.5">
                            {selectedTrace.spans.map((sp) => (
                              <li
                                key={sp.span_id}
                                className="flex items-center justify-between gap-2 rounded-lg border border-border bg-card px-3.5 py-2"
                              >
                                <span className="font-medium text-foreground">{sp.name}</span>
                                <span className="text-muted-foreground">
                                  {sp.duration_ms.toFixed(2)} ms · {sp.status}
                                </span>
                              </li>
                            ))}
                          </ol>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </section>
  );
}
