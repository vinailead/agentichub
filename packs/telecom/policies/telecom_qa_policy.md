# Telecom Contact-Center QA, Churn & Compliance Policy Corpus

## [TEL-QA-101] CPNI Identity Verification & Privacy
Agents must verify Customer Proprietary Network Information (CPNI) using a PIN, passcode, or approved one-time token before disclosing call detail records, billing line items, or account changes. Unverified third-party callers must be escalated or denied access (`abstain=true`, `risk_tier=TIER_1`).

## [TEL-QA-102] FCC Truth-in-Billing & Dispute Credits
Billing statements must clearly explain recurring charges, taxes, regulatory fees, promotional discounts, and roaming charges. Billing error credits under `$50` may be drafted as `TIER_1`; credits of `$50` or more require `TIER_2` human supervisor approval prior to ledger posting.

## [TEL-QA-103] Network Outage Root-Cause & SLA Remedies
Confirmed tower, 5G/LTE, or fiber outages affecting service for more than 4 consecutive hours must be tagged with a root-cause code (`OUTAGE_TOWER`, `OUTAGE_FIBER`, `ROAMING_HANDOFF`, `DEVICE_PROVISIONING`). Goodwill service credits `>= $50` require `TIER_2` HITL sign-off.

## [TEL-QA-104] Contact-Center QA Rubric & Call Handling
Every audited contact-center interaction is scored on a 100-point weighted rubric: CPNI verification (25%), active listening (15%), billing/technical accuracy (25%), compliance disclosure (20%), and resolution clarity (15%). Scores below 70 trigger mandatory supervisor coaching review.

## [TEL-CHURN-201] Churn Risk Detection & Retention Offers
Customers exhibiting port-out intent, competitor-switching threats, month-to-month contracts with repeated tickets, or high bill shock must be scored for churn risk (`0.0–1.0`). Risk scores `>= 0.65` qualify for a retention brief. Any monetary retention credit, loyalty bill waiver, or promotional override is `TIER_2` and requires HITL approval.

## [TEL-CHURN-202] Service Cancellation & Early Termination Fees (ETF)
All requests to disconnect a line, cancel broadband/mobile service, close an account, or waive an Early Termination Fee must be classified as `TIER_2` (`requires_hitl=true`). Agents must read mandatory cancellation disclosures and confirm billing cycle cutoff dates.

## [TEL-COMP-301] TCPA Do-Not-Call & Consent Disclosures
Outbound retention follow-ups must respect TCPA Do-Not-Call preferences and opt-out requests immediately. Automated or recurring billing adjustments require explicit verbal or written customer consent logged before submission.

## [TEL-COMP-302] Routine Plan & Account Inquiries
Standard non-dispute questions—such as data add-ons, international travel pass pricing, device upgrade eligibility, eSIM setup, or coverage map checks—are `TIER_0` read-only inquiries (`abstain=false`, `requires_hitl=false`).
