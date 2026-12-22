import { Badge } from "@/components/ui/badge";
import type { ProjectStatus } from "@/data/projects";

const STATUS_STYLES: Record<ProjectStatus, string> = {
  Live: "border border-primary/40 bg-primary/18 text-foreground",
  "In Progress": "border border-accent/60 bg-accent text-accent-foreground",
  Prototype: "border border-border bg-muted text-muted-foreground",
  Archived: "border border-border bg-muted text-muted-foreground opacity-60",
};

export function StatusChip({ status }: { status: ProjectStatus }) {
  return (
    <Badge className={STATUS_STYLES[status]} data-testid="status-chip">
      {status}
    </Badge>
  );
}
