import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Icon } from "@/components/ui/icon";
import { StatusChip } from "./StatusChip";
import { ACCENT_STYLES } from "@/lib/accent-styles";
import type { Project } from "@/data/projects";

export function ProjectCard({ project }: { project: Project }) {
  const style = ACCENT_STYLES[project.accent];

  return (
    <Card className="plum-card group flex flex-col justify-between gap-0 overflow-hidden border-border p-0 transition-all hover:-translate-y-0.5 hover:shadow-lg">
      <div
        className={`plum-banner-dots relative flex h-24 shrink-0 items-center justify-between px-6 ${style.band}`}
      >
        <div className="flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-background/85 shadow-xs">
            <Icon name={project.icon} size={24} className="text-foreground" />
          </span>
          {project.pattern && (
            <span className={`font-sans tabular-nums text-xs font-medium ${style.bandText}`}>
              {project.pattern}
            </span>
          )}
        </div>
        <StatusChip status={project.status} />
      </div>

      <div className="flex flex-1 flex-col justify-between bg-card">
        <div className="flex flex-col gap-3 p-6">
          <h3 className="font-display text-lg font-semibold text-foreground">
            {project.name}
          </h3>

          {project.businessProblem && (
            <p className="rounded-lg border border-border/70 bg-background/70 px-3 py-2 text-xs leading-relaxed text-muted-foreground">
              <span className="font-sans tabular-nums font-medium text-foreground">
                Problem:{" "}
              </span>
              {project.businessProblem}
            </p>
          )}

          <p className="text-sm leading-relaxed text-muted-foreground">
            {project.description}
          </p>

          {project.tech.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-1">
              {project.tech.map((tag) => (
                <Badge key={tag} variant="secondary" className="font-sans tabular-nums text-[11px] font-normal">
                  {tag}
                </Badge>
              ))}
            </div>
          )}
        </div>

        {project.url && (
          <div className="border-t border-border bg-surface-variant/35 px-6 py-3">
            <a
              href={project.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-sm font-medium text-foreground underline-offset-4 group-hover:underline"
            >
              View live
              <span aria-hidden className="transition-transform group-hover:translate-x-0.5">
                →
              </span>
            </a>
          </div>
        )}
      </div>
    </Card>
  );
}
