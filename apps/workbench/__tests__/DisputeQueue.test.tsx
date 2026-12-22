import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DisputeQueueClient } from "@/components/DisputeQueueClient";

const apiMocks = vi.hoisted(() => ({
  fetchSummary: vi.fn(),
  fetchDisputes: vi.fn(),
  fetchAccounts: vi.fn(),
  createDispute: vi.fn(),
}));

vi.mock("@/lib/api", () => apiMocks);

describe("DisputeQueueClient", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // jsdom lacks HTMLDialogElement.showModal/close
    HTMLDialogElement.prototype.showModal = function () {
      this.setAttribute("open", "");
    };
    HTMLDialogElement.prototype.close = function () {
      this.removeAttribute("open");
      this.dispatchEvent(new Event("close"));
    };

    apiMocks.fetchSummary.mockResolvedValue({
      total_disputes: 2,
      open_disputes: 2,
      pending_hitl: 1,
      blocked_security: 0,
      sla_at_risk: 1,
      total_provisional_credits_usd: "0.00",
      audit_chain_valid: true,
      audit_entry_count: 10,
      audit_error: null,
      pii_leakage_rate_pct: 0.0,
    });
    apiMocks.fetchAccounts.mockResolvedValue({
      accounts: [
        {
          id: "ACCT-001",
          customer_id: "CUST-001",
          customer_name: "Maya Lin",
          account_number_last4: "4821",
          product_type: "checking",
          opened_at: "2025-01-01",
          balance_usd: "6420.50",
          status: "active",
          recent_transactions: [],
        },
      ],
    });
    apiMocks.fetchDisputes.mockResolvedValue({
      disputes: [
        {
          id: "DSP-2026-001",
          case_number: "CFPB-2026-1001",
          account_id: "ACCT-001",
          account_last4: "4821",
          account_balance_usd: "6420.50",
          account_status: "active",
          customer_id: "CUST-001",
          customer_name: "Maya Lin",
          customer_segment: "premier",
          channel: "web_portal",
          category: "unauthorized_eft_fraud",
          risk_tier: "TIER_2",
          status: "pending_hitl",
          confidence: 0.92,
          disputed_amount_usd: "480.00",
          provisional_credit_due_at: "2026-12-30",
          final_resolution_due_at: "2027-02-01",
          sla_days_remaining: 4,
          narrative_preview: "Unauthorized POS debit charge.",
          thread_id: "thr-1",
          updated_at: "2026-12-19T00:00:00Z",
        },
      ],
      total: 1,
    });
  });

  it("renders KPIs and dispute queue rows and opens native Intake dialog", async () => {
    const user = userEvent.setup();
    render(<DisputeQueueClient />);

    expect(await screen.findByText("CFPB-2026-1001")).toBeInTheDocument();
    expect(screen.getByText("Verified")).toBeInTheDocument();
    expect(screen.getByText("4d left")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /New Dispute Intake/i }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "New Dispute Intake" })).toBeInTheDocument();
    });
  });
});
