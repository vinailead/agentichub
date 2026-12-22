# Retail Domain Pack — Technical Specification (`spec.md`)

- **Pack ID:** `retail`
- **Pack Name:** `Order Exception, Returns Fraud & Catalog Resolution`
- **Industry:** `Retail`
- **Categories:** `damaged_or_wrong_item`, `missing_shipment_refund`, `returns_fraud_risk`, `catalog_attribute_mismatch`, `chargeback_dispute`, `order_status_inquiry`, `ambiguous_insufficient_evidence`.
- **HITL Lock:** `TIER_2` required when net refund `>= $250`, `returns_fraud_score >= 0.65`, or `chargeback_dispute`.
