"use client";

import { Icon } from "@/components/ui/icon";
import { BrandIcon } from "@/components/ui/brand-icon";
import { Nav } from "@/components/nav/Nav";
import { NAV_ITEMS } from "@/components/nav/nav-items";
import { useActiveSection } from "@/lib/use-active-section";
import { Hero } from "@/components/sections/Hero";
import { BenchmarkShowcaseSection } from "@/components/sections/BenchmarkShowcaseSection";
import { ArchitectureBlueprintGallery } from "@/components/ArchitectureDiagrams";
import { ProjectsSection } from "@/components/sections/ProjectsSection";
import { ExperienceSection } from "@/components/sections/ExperienceSection";

const SECTION_IDS = NAV_ITEMS.map((item) => item.id);

export default function Home() {
  const activeId = useActiveSection(SECTION_IDS);

  return (
    <>
      <div aria-hidden="true" className="scroll-progress-bar" />
      <Nav activeId={activeId} />
      <main className="relative z-10">
        {/* 1. Clear FDE Identity + Verified Proof Snapshot */}
        <Hero />

        {/* 2. Proof First — 5 Live Benchmarked Vertical Packs */}
        <BenchmarkShowcaseSection />

        {/* 3. How I Architect — Fit-for-Purpose Stack & Harness */}
        <section
          id="architecture"
          className="border-b border-border/70 py-16 md:py-20"
        >
          <div className="mx-auto max-w-6xl space-y-6 px-4 sm:px-6">
            <div className="max-w-3xl space-y-2">
              <p className="font-sans text-xs font-semibold tracking-wider text-primary uppercase">
                How I Architect
              </p>
              <h2 className="font-display text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Pick the right orchestrator. Keep the harness portable.
              </h2>
              <p className="text-sm leading-relaxed text-muted-foreground sm:text-base">
                I choose <strong className="font-medium text-foreground">StateGraphHarness</strong>,{" "}
                <strong className="font-medium text-foreground">LangGraph</strong>,{" "}
                <strong className="font-medium text-foreground">DBOS</strong>, or{" "}
                <strong className="font-medium text-foreground">Temporal</strong> per use case —
                never one hammer for every nail. Security, MCP risk tiers, memory, HITL, evals,
                and tracing stay decoupled and aligned with{" "}
                <span className="text-foreground">
                  NIST AI RMF 1.0 · ISO/IEC 42001 · OWASP Agentic Top 10
                </span>
                .
              </p>
            </div>
            <ArchitectureBlueprintGallery />
          </div>
        </section>

        {/* 4. Selected Work & Background */}
        <ProjectsSection />
        <ExperienceSection />
      </main>

      {/* 5. Direct Contact */}
      <footer
        id="contact"
        className="relative z-10 overflow-hidden border-t border-border/70"
      >
        <div className="relative mx-auto max-w-6xl px-4 py-16 sm:px-6 md:py-20">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-end">
            <div className="lg:col-span-7">
              <div className="mb-4 flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/15 text-primary">
                  <Icon name="mail" size={22} />
                </span>
                <span className="font-sans text-xs tracking-wider text-muted-foreground uppercase">
                  Contact
                </span>
              </div>
              <h2 className="font-display text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Hiring a Forward-Deployed AI Engineer or scoping a regulated workflow?{" "}
                <span className="text-primary">Let&apos;s talk.</span>
              </h2>
              <p className="mt-4 max-w-xl text-base leading-relaxed text-muted-foreground">
                I reply within one business day with a direct view on architecture,
                evaluation gates, and whether AI actually fits the problem.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <a
                  href="mailto:vinoth.n@outlook.com?subject=FDE%20Role%20or%20AI%20Workflow%20Inquiry"
                  className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90"
                >
                  <Icon name="mail" size={18} />
                  vinoth.n@outlook.com
                </a>
                <a
                  href="https://www.linkedin.com/in/vinothnataraj"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-full border border-border bg-background px-4 py-2.5 text-sm font-medium text-foreground transition-all hover:border-primary hover:bg-muted"
                >
                  <BrandIcon name="linkedin" size={18} />
                  LinkedIn
                </a>
                <a
                  href="https://github.com/vinailead/agentichub"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-full border border-border bg-background px-4 py-2.5 text-sm font-medium text-foreground transition-all hover:border-primary hover:bg-muted"
                >
                  <BrandIcon name="github" size={18} />
                  GitHub (AgenticHub)
                </a>
              </div>
            </div>

            <div className="rounded-2xl border border-border bg-card p-6 lg:col-span-5">
              <p className="mb-3 font-sans text-xs font-medium tracking-wider text-muted-foreground uppercase">
                Quick links
              </p>
              <ul className="space-y-2.5 text-sm text-muted-foreground">
                <li className="flex items-start gap-2.5">
                  <span className="font-sans text-xs text-primary tabular-nums">01</span>
                  <a
                    href="https://github.com/vinailead/agentichub/tree/main/artifacts/benchmarks"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-foreground"
                  >
                    Raw 25-case live benchmark JSONs
                  </a>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="font-sans text-xs text-primary tabular-nums">02</span>
                  <a
                    href="https://github.com/vinailead/agentichub/blob/main/docs/adr/README.md"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-foreground"
                  >
                    Architecture Decision Records (ADR-001 to ADR-010)
                  </a>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="font-sans text-xs text-primary tabular-nums">03</span>
                  <a
                    href="https://github.com/vinailead/agentichub/blob/main/README.md#extending-agentichub-to-future-use-cases-client-decision-matrix"
                    target="_blank"
                    rel="noreferrer"
                    className="hover:text-foreground"
                  >
                    Multi-Stack Client Decision Matrix
                  </a>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </footer>
    </>
  );
}
