"use client";

import { motion } from "motion/react";
import { Button } from "@/components/ui/button";

const PROOF_SNAPSHOT = [
  {
    label: "Banking Reg-E (25 live cases)",
    metric: "100% F1",
    detail: "$1.67 / 1k runs vs. $4.43 Frontier (−62.3%)",
  },
  {
    label: "Insurance Claims (25 live cases)",
    metric: "95.7% Acc",
    detail: "$1.17 / 1k runs vs. $5.02 Frontier (−76.8%)",
  },
  {
    label: "Security Invariants (all 5 packs)",
    metric: "0% PII Leak",
    detail: "100% prompt-injection block rate across live runs",
  },
] as const;

export function Hero() {
  return (
    <section
      id="hero"
      className="relative overflow-hidden border-b border-border/70 px-4 pt-28 pb-16 sm:px-6 md:pt-36 md:pb-20"
    >
      <div className="relative z-10 mx-auto grid max-w-6xl grid-cols-1 items-center gap-10 lg:grid-cols-12">
        {/* Left column — direct, single-voice FDE positioning */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="flex flex-col gap-5 lg:col-span-7"
        >
          <p className="inline-flex w-fit items-center gap-2 rounded-full border border-border bg-card px-3 py-1 font-sans text-xs font-medium text-foreground">
            <span aria-hidden className="h-2 w-2 rounded-full bg-primary" />
            Vinoth Nataraj · Forward-Deployed AI Engineer
          </p>

          <h1 className="text-balance font-display text-4xl leading-[1.06] font-semibold tracking-tight text-foreground sm:text-5xl lg:text-[3.4rem]">
            I take AI workflows from{" "}
            <span className="text-primary">scoping to audited production.</span>
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Governed agent systems with deterministic guardrails, live
            benchmarks, and human-in-the-loop approvals — not prompt demos.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Button asChild size="lg">
              <a href="#benchmarks">See Live Benchmarks →</a>
            </Button>
            <Button asChild variant="outline" size="lg">
              <a
                href="https://github.com/vinailead/agentichub"
                target="_blank"
                rel="noreferrer"
              >
                View AgenticHub on GitHub
              </a>
            </Button>
          </div>
        </motion.div>

        {/* Right column — Verified Live Proof Snapshot */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
          className="rounded-2xl border border-border bg-card p-6 lg:col-span-5 lg:p-7"
        >
          <div className="flex items-center justify-between border-b border-border pb-3">
            <span className="font-sans text-xs font-semibold tracking-wider text-primary uppercase">
              Verified Proof · Live Runs
            </span>
            <span className="font-sans text-[11px] text-muted-foreground tabular-nums">
              Tiered Hybrid vs. Frontier
            </span>
          </div>

          <div className="mt-4 divide-y divide-border">
            {PROOF_SNAPSHOT.map((item) => (
              <div key={item.label} className="py-3.5 first:pt-1 last:pb-1">
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-xs font-medium text-muted-foreground">
                    {item.label}
                  </span>
                  <span className="font-display text-lg font-semibold tracking-tight text-foreground tabular-nums">
                    {item.metric}
                  </span>
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  {item.detail}
                </p>
              </div>
            ))}
          </div>

          <p className="mt-4 border-t border-border pt-3 text-[11px] text-muted-foreground">
            Un-edited metrics committed in{" "}
            <code className="rounded bg-muted px-1 py-0.5 font-mono text-[10px] text-foreground">
              artifacts/benchmarks/
            </code>{" "}
            · Honest baselines included for Retail &amp; Marketing.
          </p>
        </motion.div>
      </div>
    </section>
  );
}
