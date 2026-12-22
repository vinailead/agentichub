import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ProjectCard } from "./ProjectCard";
import type { Project } from "@/data/projects";

const liveProject: Project = {
  id: "x",
  name: "Test Project",
  description: "A test project description.",
  status: "Live",
  startedAt: "2026-01-01",
  url: "https://example.com",
  tech: ["TypeScript", "Testing"],
  icon: "code",
  accent: 0,
};

describe("ProjectCard", () => {
  it("renders the project name, description, and status chip", () => {
    render(<ProjectCard project={liveProject} />);
    expect(screen.getByText("Test Project")).toBeInTheDocument();
    expect(screen.getByText("A test project description.")).toBeInTheDocument();
    expect(screen.getByTestId("status-chip")).toHaveTextContent("Live");
  });

  it("renders a live link when a url is present", () => {
    render(<ProjectCard project={liveProject} />);
    expect(screen.getByRole("link", { name: /view live/i })).toHaveAttribute(
      "href",
      "https://example.com"
    );
  });

  it("renders no link when url is absent", () => {
    render(<ProjectCard project={{ ...liveProject, url: undefined }} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("renders each tech tag", () => {
    render(<ProjectCard project={liveProject} />);
    expect(screen.getByText("TypeScript")).toBeInTheDocument();
    expect(screen.getByText("Testing")).toBeInTheDocument();
  });
});
