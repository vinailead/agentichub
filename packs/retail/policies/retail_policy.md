# Retail Policy & Governance Corpus

## [RET-ORD-101] Damaged, Defective, or Wrong Item Delivered
Full replacement or refund applies when photographic or carrier evidence confirms transit damage or wrong SKU. Refunds `< $250` may be drafted at `TIER_1`; refunds `>= $250` require `TIER_2` HITL approval.

## [RET-SHP-102] Lost or Missing Shipment Refunds
Orders marked undelivered past SLA grace window qualify for reship or refund after carrier scan check. Refunds `>= $250` require `TIER_2` supervisor approval.

## [RET-FRD-201] Returns Fraud, Wardrobing & Empty-Box Abuse
Accounts with high 90-day return rates, repeated empty-box claims, mismatched item weight scans, or high-value new-account returns must be scored for returns fraud (`0.0–1.0`). Scores `>= 0.65` require `TIER_2` HITL hold.

## [RET-CAT-202] Catalog Attribute & Listing Mismatch
Resolves conflicting SKU dimensions, material specs, allergens, or price-tag mismatches against supplier truth feeds before updating product listings (`TIER_1` draft).

## [RET-CBK-301] Payment Chargeback & Dispute Escalation
All formal bank chargebacks and friendly-fraud disputes must be routed to `TIER_2` HITL review with carrier proof-of-delivery evidence packet.

## [RET-INQ-401] Routine Order Status & Return Window Inquiries
Non-dispute tracking lookups, return-window checks, and store-credit policy questions are `TIER_0` read-only inquiries (`requires_hitl=false`).
