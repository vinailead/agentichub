import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ProjectsSection } from "./ProjectsSection";

describe("ProjectsSection", () => {
  it("shows all projects by default", () => {
    render(<ProjectsSection />);
    expect(screen.getByText("Telecom Call Intelligence")).toBeInTheDocument();
    expect(screen.getByText("Clearspend")).toBeInTheDocument();
  });

  it("filters to only Live projects when the Live tab is selected", async () => {
    const user = userEvent.setup();
    render(<ProjectsSection />);
    await user.click(screen.getByRole("tab", { name: "Live" }));
    expect(screen.getByText("Telecom Call Intelligence")).toBeInTheDocument();
    expect(screen.queryByText("Clearspend")).not.toBeInTheDocument();
  });

  it("filters to only Prototype projects when the Prototype tab is selected", async () => {
    const user = userEvent.setup();
    render(<ProjectsSection />);
    await user.click(screen.getByRole("tab", { name: "Prototype" }));
    expect(screen.getByText("Clearspend")).toBeInTheDocument();
    expect(screen.queryByText("Telecom Call Intelligence")).not.toBeInTheDocument();
  });
});
