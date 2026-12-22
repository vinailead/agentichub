import { describe, expect, it } from "vitest";
import {
  formatCategoryLabel,
  formatSlaCountdown,
  formatStatusLabel,
  formatUsd,
} from "@/lib/format";

describe("formatting utilities", () => {
  it("formats USD currency reliably", () => {
    expect(formatUsd("6420.50")).toBe("$6,420.50");
    expect(formatUsd(480)).toBe("$480.00");
    expect(formatUsd("invalid")).toBe("$0.00");
  });

  it("computes SLA countdown urgency accurately", () => {
    expect(formatSlaCountdown(null)).toEqual({ label: "Not computed", urgent: false });
    expect(formatSlaCountdown(-2)).toEqual({ label: "2d overdue", urgent: true });
    expect(formatSlaCountdown(0)).toEqual({ label: "Due today", urgent: true });
    expect(formatSlaCountdown(4)).toEqual({ label: "4d left", urgent: true });
    expect(formatSlaCountdown(12)).toEqual({ label: "12d left", urgent: false });
  });

  it("maps statuses and categories cleanly", () => {
    expect(formatStatusLabel("pending_hitl")).toBe("Pending HITL");
    expect(formatCategoryLabel("unauthorized_eft_fraud")).toBe("Unauthorized EFT");
    expect(formatCategoryLabel(null)).toBe("Unclassified");
  });
});
