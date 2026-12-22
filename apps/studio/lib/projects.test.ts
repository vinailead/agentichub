import { describe, it, expect } from "vitest";
import { filterProjectsByStatus } from "./projects";
import type { Project } from "@/data/projects";

const sample: Project[] = [
  { id: "a", name: "A", description: "", status: "Live", startedAt: "2026-01-01", tech: [], icon: "code", accent: 0 },
  { id: "b", name: "B", description: "", status: "In Progress", startedAt: "2026-02-01", tech: [], icon: "code", accent: 1 },
  { id: "c", name: "C", description: "", status: "Live", startedAt: "2026-03-01", tech: [], icon: "code", accent: 2 },
];

describe("filterProjectsByStatus", () => {
  it("returns only projects matching the given status", () => {
    expect(filterProjectsByStatus(sample, "Live")).toEqual([sample[0], sample[2]]);
  });

  it("returns all projects when status is 'All'", () => {
    expect(filterProjectsByStatus(sample, "All")).toEqual(sample);
  });

  it("returns an empty array when no project matches", () => {
    expect(filterProjectsByStatus(sample, "Archived")).toEqual([]);
  });
});
