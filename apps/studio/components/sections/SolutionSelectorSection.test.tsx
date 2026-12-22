import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SolutionSelectorSection } from "./SolutionSelectorSection";

describe("SolutionSelectorSection", () => {
  it("shows the default support triage recommendation and switches when another scenario is clicked", async () => {
    const user = userEvent.setup();
    render(<SolutionSelectorSection />);

    expect(
      screen.getByText("Classifier + Deterministic Routing Workflow")
    ).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Skip AI" }));

    expect(
      screen.getByText("Deterministic Software (Do Not Use AI)")
    ).toBeInTheDocument();
  });
});
