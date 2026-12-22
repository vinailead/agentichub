"use client";

import { useState } from "react";
import { motion } from "motion/react";
import { Icon } from "@/components/ui/icon";
import { SectionHeading } from "@/components/SectionHeading";
import { INDUSTRY_STANDARDS, CONSULTING_FAQS } from "@/data/consulting";

const PILLAR_ICONS: Record<string, string> = {
  workflows: "schema",
  evals: "fact_check",
  grounding: "shield",
  governance: "account_balance",
};

const PILLAR_FOCUS: Record<string, string> = {
  workflows: "Frontier & Open-Weight Orchestration",
  evals: "Golden Datasets & Tiered Inference",
  grounding: "Hybrid RAG & Defense-in-Depth",
  governance: "LLMOps & Accountable Autonomy",
};

export function IndustryStandardsSection() {
  const [activeId, setActiveId] = useState(INDUSTRY_STANDARDS[0].id);
  const active =
    INDUSTRY_STANDARDS.find((item) => item.id === activeId) ??
    INDUSTRY_STANDARDS[0];

  return (
    <section id="standards" className="border-b border-border/70 py-16 md:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="mb-10 flex flex-col gap-3">
          <SectionHeading icon="verified_user" className="mb-1">
            Frontier LLM &amp; Open-Source Engineering Framework
          </SectionHeading>
          <p className="max-w-2xl text-base leading-relaxed text-muted-foreground">
            Rather than tying your stack to one vendor or ad-hoc prompt hacks,
            my assessments and builds use a reusable four-pillar engineering
            framework that adapts cleanly across frontier APIs and self-hosted
            open-weight models.
          </p>
        </div>

        {/* Interactive 4-Pillar Convergence Strip */}
        <div
          role="tablist"
          aria-label="Frontier and open-source AI engineering pillars"
          className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4"
        >
          {INDUSTRY_STANDARDS.map((standard, idx) => {
            const isSelected = standard.id === active.id;
            const iconName = PILLAR_ICONS[standard.id] ?? "verified_user";
            return (
              <button
                key={standard.id}
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => setActiveId(standard.id)}
                className={`group flex flex-col items-start gap-2 rounded-2xl border p-4 text-left transition-all ${
                  isSelected
                    ? "border-primary bg-primary text-primary-foreground shadow-md"
                    : "plum-card border-border text-foreground hover:border-primary/50"
                }`}
              >
                <div className="flex w-full items-center justify-between gap-2">
                  <span
                    className={`flex h-8 w-8 items-center justify-center rounded-lg ${
                      isSelected
                        ? "bg-primary-foreground/15 text-primary-foreground"
                        : "bg-primary-container text-on-primary-container"
                    }`}
                  >
                    <Icon name={iconName} size={18} />
                  </span>
                  <span
                    className={`font-sans tabular-nums text-[10px] font-semibold tracking-wider uppercase ${
                      isSelected
                        ? "text-primary-foreground/80"
                        : "text-muted-foreground"
                    }`}
                  >
                    0{idx + 1} / Pillar
                  </span>
                </div>
                <div>
                  <span className="block font-display text-sm font-bold">
                    {standard.provider}
                  </span>
                  <span
                    className={`mt-0.5 block font-sans tabular-nums text-[11px] leading-snug ${
                      isSelected
                        ? "text-primary-foreground/85"
                        : "text-muted-foreground"
                    }`}
                  >
                    {PILLAR_FOCUS[standard.id] ?? standard.framework}
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        {/* Active Playbook Specification Panel */}
        <motion.div
          key={active.id}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: "easeOut" }}
          role="tabpanel"
          aria-label={active.provider}
          className="plum-card overflow-hidden rounded-2xl border border-primary/25"
        >
          <div className="plum-banner-dots flex flex-wrap items-center justify-between gap-4 border-b border-border/80 bg-primary-container/30 px-6 py-5 sm:px-8">
            <div>
              <p className="font-sans tabular-nums text-xs font-semibold tracking-wider text-primary uppercase">
                {active.provider} · Reusable Engineering Pillar
              </p>
              <h3 className="mt-1 font-display text-xl font-bold tracking-tight text-foreground sm:text-2xl">
                {active.framework}
              </h3>
            </div>
            <span className="rounded-full border border-primary/30 bg-card px-3 py-1 font-sans tabular-nums text-xs font-medium text-foreground">
              {PILLAR_FOCUS[active.id]}
            </span>
          </div>

          <div className="grid grid-cols-1 gap-6 p-6 sm:p-8 lg:grid-cols-12">
            <div className="flex flex-col gap-5 lg:col-span-8">
              <p className="text-base font-semibold text-foreground">
                {active.tagline}
              </p>

              <div className="grid grid-cols-1 gap-3">
                {active.principles.map((principle, i) => (
                  <div
                    key={principle}
                    className="flex items-start gap-3 rounded-xl border border-border/80 bg-surface-variant/35 p-3.5 text-sm leading-relaxed text-foreground"
                  >
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-primary-container font-sans tabular-nums text-xs font-bold text-on-primary-container">
                      0{i + 1}
                    </span>
                    <span>{principle}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="flex flex-col justify-between gap-4 rounded-2xl border border-primary/25 bg-primary-container/45 p-5 lg:col-span-4">
              <div>
                <div className="mb-2 flex items-center gap-2">
                  <Icon
                    name="engineering"
                    size={18}
                    className="text-on-primary-container"
                  />
                  <p className="font-sans tabular-nums text-[11px] font-bold tracking-wider text-on-primary-container uppercase">
                    How I apply this on client work
                  </p>
                </div>
                <p className="text-sm leading-relaxed text-on-primary-container">
                  {active.inPractice}
                </p>
              </div>
              <div className="border-t border-primary/20 pt-3 font-sans tabular-nums text-[11px] text-on-primary-container/85">
                Vendor-neutral · Audited per engagement
              </div>
            </div>
          </div>
        </motion.div>

        {/* Native <details> FAQ accordion per Modern Web Guidance */}
        <div className="plum-card mt-10 rounded-2xl border border-border px-6 py-5 sm:px-8">
          <div className="mb-2 flex items-center gap-2">
            <Icon name="help" size={18} className="text-primary" />
            <h3 className="font-sans tabular-nums text-xs font-semibold tracking-wider text-muted-foreground uppercase">
              Questions clients ask before we start
            </h3>
          </div>
          <div className="consulting-accordion">
            {CONSULTING_FAQS.map((faq) => (
              <details key={faq.question}>
                <summary className="text-sm font-semibold sm:text-base">
                  {faq.question}
                </summary>
                <div className="pb-4 pl-7 text-sm leading-relaxed text-muted-foreground">
                  {faq.answer}
                </div>
              </details>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
