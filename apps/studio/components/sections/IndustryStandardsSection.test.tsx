import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { IndustryStandardsSection } from "./IndustryStandardsSection";

describe("IndustryStandardsSection", () => {
  it("displays Context & Harness Engineering by default and switches across all four frontier engineering pillars", async () => {
    const user = userEvent.setup();
    render(<IndustryStandardsSection />);

    expect(
      screen.getByRole("heading", { name: "Lean Harnesses, Context Budgets & Durable StateGraphs" })
    ).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Evals & Tokenomics/i }));
    expect(
      screen.getByRole("heading", { name: "Producer/Checker Gates & Tiered Model Routing" })
    ).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Active Metadata & MCP/i }));
    expect(
      screen.getByRole("heading", { name: "Lineage-Aware Context Layer & Runtime Policy Enforcement" })
    ).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: /Observability & ADLC/i }));
    expect(
      screen.getByRole("heading", { name: "Super-Step Replay, Provenance & Human Accountability" })
    ).toBeInTheDocument();
  });

  it("renders native details/summary FAQ items", () => {
    render(<IndustryStandardsSection />);
    expect(
      screen.getByText("How do you decide whether a workflow actually needs AI?")
    ).toBeInTheDocument();
  });
});
