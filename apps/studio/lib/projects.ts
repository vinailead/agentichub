import type { Project, ProjectStatus } from "@/data/projects";

export function filterProjectsByStatus(
  projects: Project[],
  status: ProjectStatus | "All"
): Project[] {
  if (status === "All") return projects;
  return projects.filter((project) => project.status === status);
}
