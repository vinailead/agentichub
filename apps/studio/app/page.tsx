"use client";

import { Icon } from "@/components/ui/icon";
import { BrandIcon } from "@/components/ui/brand-icon";
import { Nav } from "@/components/nav/Nav";
import { NAV_ITEMS } from "@/components/nav/nav-items";
import { useActiveSection } from "@/lib/use-active-section";
import { Hero } from "@/components/sections/Hero";
import { ConsultingPracticeSection } from "@/components/sections/ConsultingPracticeSection";
import { SolutionSelectorSection } from "@/components/sections/SolutionSelectorSection";
import { IndustryStandardsSection } from "@/components/sections/IndustryStandardsSection";
import { BenchmarkShowcaseSection } from "@/components/sections/BenchmarkShowcaseSection";
import { ProjectsSection } from "@/components/sections/ProjectsSection";
import { ExperienceSection } from "@/components/sections/ExperienceSection";
import { ArchitectureBlueprintGallery } from "@/components/ArchitectureDiagrams";
import { EvidencePledgeSection } from "@/components/EvidencePledge";

const SECTION_IDS = NAV_ITEMS.map((item) => item.id);

export default function Home() {
  const activeId = useActiveSection(SECTION_IDS);

  return (
    <>
      <div aria-hidden="true" className="scroll-progress-bar" />
      <Nav activeId={activeId} />
      <main className="relative z-10">
        <Hero />
        <ConsultingPracticeSection />
        <SolutionSelectorSection />
        <IndustryStandardsSection />
        <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
          <ArchitectureBlueprintGallery />
        </div>
        <BenchmarkShowcaseSection />
        <ProjectsSection />
        <ExperienceSection />
        <EvidencePledgeSection />
      </main>
      <footer id="contact" className="relative z-10 overflow-hidden border-t border-border/70">
        <div className="relative mx-auto max-w-6xl px-4 py-16 sm:px-6 md:py-20">
          <div className="grid grid-cols-1 gap-10 lg:grid-cols-12 lg:items-end">
            <div className="lg:col-span-7">
              <div className="mb-4 flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/15 text-primary">
                  <Icon name="mail" size={22} />
                </span>
                <span className="font-sans tabular-nums text-xs tracking-wider text-muted-foreground uppercase">
                  Start a conversation
                </span>
              </div>
              <h2 className="font-display text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
                Have a workflow that feels manual, slow, or expensive?{" "}
                <span className="text-primary">Let&apos;s look at it.</span>
              </h2>
              <p className="mt-4 max-w-xl text-base leading-relaxed text-muted-foreground">
                Available for AI workflow assessments, architecture
                reviews, and hands-on production builds. Send a short note with
                the process you&apos;re trying to improve — I&apos;ll reply
                within one business day with honest thoughts on whether AI fits.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <a
                  href="mailto:vinoth.n@outlook.com?subject=AI%20Workflow%20Assessment%20Inquiry"
                  className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-opacity hover:opacity-90"
                >
                  <Icon name="mail" size={18} />
                  vinoth.n@outlook.com
                </a>
                <a
                  href="https://www.linkedin.com/in/vinothnataraj"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-background px-4 py-2.5 text-sm font-medium text-foreground transition-all hover:border-primary hover:bg-muted"
                >
                  <BrandIcon name="linkedin" size={18} />
                  LinkedIn
                </a>
                <a
                  href="https://github.com/vindon"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-background px-4 py-2.5 text-sm font-medium text-foreground transition-all hover:border-primary hover:bg-muted"
                >
                  <BrandIcon name="github" size={18} />
                  GitHub
                </a>
                <a
                  href="https://x.com/vinailead"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-background px-4 py-2.5 text-sm font-medium text-foreground transition-all hover:border-primary hover:bg-muted"
                >
                  <BrandIcon name="x" size={18} />
                  X / Twitter
                </a>
              </div>
            </div>

            <div className="rounded-2xl border border-border bg-card p-6 lg:col-span-5">
              <p className="mb-3 font-sans tabular-nums text-xs font-medium tracking-wider text-muted-foreground uppercase">
                Helpful context for a first note
              </p>
              <ul className="space-y-2.5 text-sm text-muted-foreground">
                <li className="flex items-start gap-2.5">
                  <span className="font-sans tabular-nums text-xs text-primary">01</span>
                  <span>Which team or workflow is feeling the bottleneck today</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="font-sans tabular-nums text-xs text-primary">02</span>
                  <span>Rough volume (tickets, calls, documents, or hours/week)</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <span className="font-sans tabular-nums text-xs text-primary">03</span>
                  <span>Whether you need an audit, architecture spec, or a build</span>
                </li>
              </ul>
            </div>
          </div>

          <div className="mt-12 flex flex-wrap items-center justify-between gap-4 border-t border-border/70 pt-6 font-sans tabular-nums text-xs text-muted-foreground">
            <span>© {new Date().getFullYear()} Vinoth Nataraj</span>
            <span>AI Consulting · Architecture · Production Builds</span>
          </div>
        </div>
      </footer>
    </>
  );
}
