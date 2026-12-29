import { describe, it, expect } from "vitest";
import { render, screen, fireEvent, within, waitFor } from "@testing-library/react";
import { BenchmarkShowcaseSection } from "./BenchmarkShowcaseSection";

describe("BenchmarkShowcaseSection", () => {
  it("renders the Proven AI Use Cases gallery with scheduled and domain workflows", () => {
    render(<BenchmarkShowcaseSection />);

    expect(screen.getByRole("heading", { name: "Proven AI Use Cases" })).toBeInTheDocument();
    expect(screen.getByText("Banking Dispute Handler")).toBeInTheDocument();
    expect(screen.getByText("Daily SignalHarvest Digest")).toBeInTheDocument();
    expect(screen.getByText("Nightly Eval & RSI Auditor")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Open Live Benchmarks Lab/i }),
    ).toHaveAttribute("href", "http://localhost:3001/benchmarks");
  });

  it("filters templates by trigger and domain", () => {
    render(<BenchmarkShowcaseSection />);

    const triggerGroup = screen.getByRole("group", { name: /Filter by workflow trigger/i });
    fireEvent.click(within(triggerGroup).getByRole("button", { name: "Scheduled" }));

    expect(screen.getByText("Daily SignalHarvest Digest")).toBeInTheDocument();
    expect(screen.getByText("Nightly Eval & RSI Auditor")).toBeInTheDocument();
    expect(screen.queryByText("Banking Dispute Handler")).not.toBeInTheDocument();

    fireEvent.click(within(triggerGroup).getByRole("button", { name: "All Schedules" }));
    const domainGroup = screen.getByRole("group", { name: /Filter by domain/i });
    fireEvent.click(within(domainGroup).getByRole("button", { name: "Insurance" }));

    expect(screen.getByText("Insurance FNOL & Policy Check")).toBeInTheDocument();
    expect(screen.queryByText("Banking Dispute Handler")).not.toBeInTheDocument();
  });

  it("opens the blueprint drawer with 3-way scorecard, SDD spec, and OTel traces", async () => {
    render(<BenchmarkShowcaseSection />);

    const bankingCard = screen.getByText("Banking Dispute Handler").closest("article");
    expect(bankingCard).not.toBeNull();
    fireEvent.click(within(bankingCard!).getByRole("button", { name: "Inspect Blueprint" }));

    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText(/Track A: Open-Weight/i)).toBeInTheDocument();
    expect(within(dialog).getByText(/Track B: Frontier API/i)).toBeInTheDocument();
    expect(within(dialog).getByText(/Track C: Tiered Hybrid/i)).toBeInTheDocument();
    expect(
      within(dialog).getByRole("link", { name: /Open Dispute Workbench/i }),
    ).toHaveAttribute("href", "http://localhost:3001/");

    fireEvent.click(within(dialog).getByRole("tab", { name: /SDD & ADLC Spec/i }));
    expect(within(dialog).getByRole("button", { name: "problem.md" })).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("tab", { name: /OTel Trace Replay/i }));
    expect(within(dialog).getByText(/trace_id:/i)).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Close drawer" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });
});
