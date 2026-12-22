import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { CaseWorkbenchClient } from "@/components/CaseWorkbenchClient";

const apiMocks = vi.hoisted(() => ({
  fetchDisputeDossier: vi.fn(),
  fetchHealth: vi.fn(),
  streamDisputeInvestigation: vi.fn(),
  submitHitlDecision: vi.fn(),
}));

vi.mock("@/lib/api", () => apiMocks);

function makeDossier(balance: string, status = "pending_hitl") {
  return {
    dispute: {
      id: "DSP-2026-001",
      case_number: "CFPB-2026-1001",
      channel: "web_portal",
      raw_narrative_redacted: "Unauthorized debit withdrawal of $480.00.",
      category: "unauthorized_eft_fraud",
      risk_tier: "TIER_2",
      status,
      confidence: 0.92,
      disputed_amount_usd: "480.00",
      access_device_stolen: true,
      discovered_at: "2026-12-19",
      statement_transmitted_at: "2026-12-07",
      statutory_liability_cap_usd: "50.00",
      provisional_credit_due_at: "2027-01-04",
      final_resolution_due_at: "2027-03-19",
      sla_days_remaining: 10,
      thread_id: "thr-1",
      created_at: "2026-12-19T00:00:00Z",
      updated_at: "2026-12-19T00:00:00Z",
    },
    customer: {
      id: "CUST-001",
      full_name: "Maya Lin",
      email_masked: "m***@northstar.example",
      segment: "premier",
      kyc_verified: true,
    },
    account: {
      id: "ACCT-001",
      account_number_last4: "4821",
      product_type: "checking",
      opened_at: "2024-01-01",
      balance_usd: balance,
      status: "active",
    },
    matched_transaction_id: "TX-D001",
    ledger_transactions: [
      {
        id: "TX-D001",
        posted_at: "2026-12-18T00:00:00Z",
        amount_usd: "480.00",
        merchant_name: "Metro Electronics POS #441",
        channel: "pos_debit",
        status: "posted",
      },
    ],
    provisional_credits: [],
    retrieved_clauses: [
      {
        section_id: "REG-E-101",
        cfr_citation: "12 CFR §1005.6",
        title: "Unauthorized EFT",
        body: "Unauthorized EFT rules",
        bm25_score: 2.1,
        vector_score: 0.72,
        rrf_score: 0.032,
      },
    ],
    statutory_calc: {
      deadlines: {
        notice_date: "2026-12-19",
        account_opened_date: "2024-01-01",
        is_new_account: false,
        is_pos_debit: true,
        is_foreign: false,
        provisional_credit_business_days: 10,
        provisional_credit_due_date: "2027-01-04",
        final_resolution_calendar_days: 90,
        final_resolution_due_date: "2027-03-19",
        provisional_credit_notice_days: 2,
        applicable_cfr_sections: ["12 CFR §1005.11(c)(1)"],
      },
      liability: {
        disputed_amount_usd: "480.00",
        consumer_liability_cap_usd: "50.00",
        institution_provisional_credit_usd: "430.00",
        access_device_stolen: true,
        days_since_discovery: 0,
        days_since_statement: 12,
        uncapped: false,
        cfr_citation: "12 CFR §1005.6(b)(1)",
        rationale: "Reported within 2 business days; cap $50.00.",
      },
    },
    producer_output: null,
    checker_verdict: {
      approved: true,
      severity: "pass",
      citation_grounded: true,
      math_consistent: true,
      risk_tier_compliant: true,
      pii_clean: true,
      checker_mode: "deterministic_only",
      checker_model: null,
      findings: [],
    },
    consumer_notice_text: "BANKING DISPUTE HANDLER NOTICE",
    last_trace: null,
    audit_trail: [],
  };
}

describe("CaseWorkbenchClient", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    apiMocks.fetchHealth.mockResolvedValue({ status: "ok", live_ready: false, models: {} });
    apiMocks.fetchDisputeDossier
      .mockResolvedValueOnce(makeDossier("6420.50", "pending_hitl"))
      .mockResolvedValueOnce(makeDossier("6900.50", "approved_credited"));
    apiMocks.submitHitlDecision.mockResolvedValue({
      status: "approved_credited",
      idempotent_replay: false,
      ledger_entry_ref: "PROV-999",
      credited_amount_usd: "480.00",
      account_balance_usd: "6900.50",
    });
  });

  it("displays Checker verdict and updates live Account Balance on HITL approve", async () => {
    const user = userEvent.setup();
    render(<CaseWorkbenchClient disputeId="DSP-2026-001" />);

    expect(await screen.findByText("CFPB-2026-1001")).toBeInTheDocument();
    expect(screen.getByTestId("live-account-balance")).toHaveTextContent("$6,420.50");
    expect(screen.getByText("PASS")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Approve & Post Provisional Credit/i }));

    await waitFor(() => {
      expect(screen.getByTestId("live-account-balance")).toHaveTextContent("$6,900.50");
    });
    expect(screen.getByText(/PROV-999/)).toBeInTheDocument();
  });
});
