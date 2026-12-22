"use client";

import { motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { EvidencePledgeStamp } from "@/components/EvidencePledge";

export function Hero() {
  return (
    <section
      id="hero"
      className="relative overflow-hidden border-b border-border/70 px-4 pt-28 pb-16 sm:px-6 md:pt-36 md:pb-20"
    >
      <div className="relative z-10 mx-auto grid max-w-6xl grid-cols-1 items-stretch gap-8 lg:grid-cols-12 lg:gap-10">
        {/* Left editorial column — direct buyer-first voice */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
          className="flex flex-col justify-center gap-6 lg:col-span-7"
        >
          <div className="flex flex-wrap items-center gap-3">
            <EvidencePledgeStamp />
            <span className="font-sans text-xs text-muted-foreground tabular-nums">
              Chennai, India · Global Remote
            </span>
          </div>

          <h1 className="text-balance font-display text-4xl leading-[1.06] font-semibold tracking-tight text-foreground sm:text-5xl lg:text-[3.5rem]">
            Reliable AI for{" "}
            <span className="text-primary">real business work.</span>
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Assess what to automate, test it safely on real data, and put it
            into production with human oversight.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Button asChild size="lg">
              <a href="#framework">Start Workflow Assessment →</a>
            </Button>
            <Button asChild variant="outline" size="lg">
              <a href="#benchmarks">Explore Live Benchmarks</a>
            </Button>
          </div>
        </motion.div>

        {/* Right column — Two Concrete Engagement Tracks */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
          className="flex flex-col justify-between rounded-2xl border border-border bg-card p-6 lg:col-span-5 lg:p-7"
        >
          <div>
            <p className="font-sans text-[11px] font-semibold tracking-wider text-primary uppercase">
              Two Ways We Work With Teams
            </p>

            <div className="mt-4 divide-y divide-border border-y border-border">
              <div className="py-4">
                <div className="flex items-center justify-between font-sans text-[11px] uppercase tabular-nums">
                  <span className="font-semibold text-primary">
                    01 · Assessment
                  </span>
                  <span className="text-muted-foreground">Before You Build</span>
                </div>
                <p className="mt-1.5 text-sm font-semibold text-foreground">
                  AI Readiness &amp; Workflow Scoping
                </p>
                <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                  Decide whether to build, buy, or skip AI. Leave with a clear
                  workflow plan, risk list, cost model, and starter eval set.
                </p>
                <a
                  href="#framework"
                  className="mt-2.5 inline-block text-xs font-medium text-foreground underline-offset-4 transition-colors hover:text-primary hover:underline"
                >
                  Run Solution Selector →
                </a>
              </div>

              <div className="py-4">
                <div className="flex items-center justify-between font-sans text-[11px] uppercase tabular-nums">
                  <span className="font-semibold text-primary">
                    02 · Solutions
                  </span>
                  <span className="text-muted-foreground">
                    Shadow to Production
                  </span>
                </div>
                <p className="mt-1.5 text-sm font-semibold text-foreground">
                  Applied AI Systems &amp; Governance
                </p>
                <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                  Connect AI safely to live company tools, verify accuracy in
                  shadow mode, and ship with role-based access and human
                  approvals.
                </p>
                <a
                  href="#benchmarks"
                  className="mt-2.5 inline-block text-xs font-medium text-foreground underline-offset-4 transition-colors hover:text-primary hover:underline"
                >
                  Inspect 5 Live Vertical Packs ↓
                </a>
              </div>
            </div>
          </div>

          <p className="mt-5 font-sans text-[11px] text-muted-foreground tabular-nums">
            Shadow-tested before launch · Human approval on writes ·
            Vendor-independent
          </p>
        </motion.div>
      </div>
    </section>
  );
}
