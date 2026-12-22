export function formatUsd(amount: string | number): string {
  const num = typeof amount === "number" ? amount : Number.parseFloat(amount);
  if (!Number.isFinite(num)) return "$0.00";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatShortDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00Z` : iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(d);
}

export function formatStatusLabel(status: string): string {
  switch (status) {
    case "open":
      return "Open";
    case "investigating":
      return "Investigating";
    case "pending_hitl":
      return "Pending HITL";
    case "approved_credited":
      return "Credited";
    case "escalated_cfpb":
      return "CFPB Escalated";
    case "resolved":
      return "Resolved";
    case "rejected":
      return "Rejected";
    case "blocked_security":
      return "Blocked (Security)";
    default:
      return status.replaceAll("_", " ");
  }
}

export function formatCategoryLabel(category: string | null): string {
  if (!category) return "Unclassified";
  switch (category) {
    case "unauthorized_eft_fraud":
      return "Unauthorized EFT";
    case "billing_error":
      return "Billing Error";
    case "fee_dispute":
      return "Fee Dispute";
    case "account_closure_freeze":
      return "Account Freeze / Closure";
    case "general_deposit_inquiry":
      return "Deposit Inquiry";
    case "ambiguous_insufficient_evidence":
      return "Ambiguous (Abstain)";
    case "blocked_security_event":
      return "Security Blocked";
    default:
      return category.replaceAll("_", " ");
  }
}

export function riskTierBadgeClass(tier: string | null): string {
  switch (tier) {
    case "TIER_2":
      return "bg-rose-50 text-rose-800 border-rose-200";
    case "TIER_1":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "TIER_0":
      return "bg-emerald-50 text-emerald-800 border-emerald-200";
    default:
      return "bg-slate-100 text-slate-600 border-slate-200";
  }
}

export function statusBadgeClass(status: string): string {
  switch (status) {
    case "pending_hitl":
      return "bg-amber-50 text-amber-900 border-amber-300";
    case "approved_credited":
    case "resolved":
      return "bg-emerald-50 text-emerald-800 border-emerald-200";
    case "blocked_security":
    case "rejected":
    case "escalated_cfpb":
      return "bg-rose-50 text-rose-800 border-rose-200";
    default:
      return "bg-sky-50 text-sky-800 border-sky-200";
  }
}

export function formatSlaCountdown(days: number | null): {
  label: string;
  urgent: boolean;
} {
  if (days === null) return { label: "Not computed", urgent: false };
  if (days < 0) return { label: `${Math.abs(days)}d overdue`, urgent: true };
  if (days === 0) return { label: "Due today", urgent: true };
  return { label: `${days}d left`, urgent: days <= 5 };
}
