"use client";

import { useState } from "react";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { ProjectCard } from "@/components/ProjectCard";
import { SectionHeading } from "@/components/SectionHeading";
import { filterProjectsByStatus } from "@/lib/projects";
import { PROJECTS } from "@/data/projects";
import type { ProjectStatus } from "@/data/projects";

const TABS: Array<ProjectStatus | "All"> = ["All", "Live", "In Progress", "Prototype", "Archived"];

export function ProjectsSection() {
  const [status, setStatus] = useState<ProjectStatus | "All">("All");
  const visible = filterProjectsByStatus(PROJECTS, status);

  return (
    <section
      id="projects"
      className="border-b border-border/70 py-16 md:py-20"
    >
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="mb-8 flex flex-col gap-3">
          <SectionHeading icon="deployed_code" className="mb-1">
            Built &amp; Shipped Systems
          </SectionHeading>
          <p className="max-w-2xl text-base leading-relaxed text-muted-foreground">
            Strategy backed by working software. Since January 2026, I have
            designed and shipped {PROJECTS.length} production-ready AI systems
            spanning quality assurance, enterprise search, market intelligence,
            and real-time customer support.
          </p>
        </div>

        <Tabs value={status} onValueChange={(value) => setStatus(value as ProjectStatus | "All")}>
          <TabsList>
            {TABS.map((tab) => (
              <TabsTrigger key={tab} value={tab}>
                {tab}
              </TabsTrigger>
            ))}
          </TabsList>
          {TABS.map((tab) => (
            <TabsContent key={tab} value={tab}>
              <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-2">
                {visible.map((project) => (
                  <ProjectCard key={project.id} project={project} />
                ))}
              </div>
            </TabsContent>
          ))}
        </Tabs>
      </div>
    </section>
  );
}
