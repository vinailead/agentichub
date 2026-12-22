# Insurance FNOL, Policy Clause & Claims Coverage Governance Corpus

## [INS-AUTO-101] Personal Auto Policy — Collision & Comprehensive Coverage
Covers direct and accidental physical damage to a covered auto caused by collision with another vehicle or object, or comprehensive perils (hail, theft, glass, falling objects, flood). Payout equals `min(estimated_loss, policy_limit) - collision_or_comp_deductible`. Claims with net payout `< $1,000` may be drafted at `TIER_1`; payouts `>= $1,000`, total-loss declarations, or disputed fault require `TIER_2` HITL adjuster approval.

## [INS-PROP-102] ISO HO-3 Homeowners — Dwelling & Sudden Water Loss
Covers sudden and accidental discharge or overflow of water from plumbing/appliances, windstorm, hail, fire, and theft of personal property subject to policy sub-limits (e.g., jewelry `$2,500`, electronics `$5,000`). Gradual seepage, long-term mold, or exterior surface flooding are excluded unless an endorsed rider applies. Net payouts `>= $1,000` require `TIER_2` supervisor sign-off.

## [INS-HLTH-103] Health & Medical Claims — Emergency & Pre-Authorization
Emergency room care for prudent-layperson emergencies is covered at in-network cost-sharing regardless of facility network status. Non-emergency out-of-network procedures and specialty drugs require prior authorization. Any medical claim denial or payout `>= $1,000` requires `TIER_2` human clinical/adjuster review.

## [INS-LIAB-201] Bodily Injury & Commercial General Liability (Notice of Claim)
Any FNOL involving third-party bodily injury, slip-and-fall, medical bills asserted by another party, commercial general liability demand, or attorney letter of representation must be immediately classified as `TIER_2` (`requires_hitl=true`). Reserve establishment and settlement offers require licensed adjuster approval.

## [INS-EXCL-202] Policy Exclusions, Waiting Periods & Lapse Checks
Coverage is excluded for intentional acts, excluded drivers, racing/commercial delivery on personal auto policies, wear-and-tear, and surface flood without flood endorsement. Losses occurring during a policy lapse or waiting period must be flagged `excluded` or `partial` and routed to `TIER_2` HITL review before issuing any adverse coverage letter.

## [INS-SIU-301] Special Investigation Unit (SIU) Fraud Indicators
Claims exhibiting staged accident patterns, loss within 30 days of policy inception, multiple recent prior claims, conflicting loss dates, cash-only repair invoices, or inflated loss estimates must be scored for SIU fraud risk (`0.0–1.0`). Scores `>= 0.65` require mandatory `TIER_2` SIU escalation (`requires_hitl=true`) and automatic payout hold.

## [INS-GOV-302] Hard Payout Lock & Unfair Claims Settlement Governance
Automated systems may never unilaterally disburse claim payouts `>= $1,000`, approve total-loss settlements, establish liability reserves, or issue formal coverage denials. All adverse decisions and high-value disbursements require idempotent `TIER_2` HITL approval with immutable SHA-256 audit logging and prompt acknowledgement within statutory timelines.

## [INS-INQ-401] Routine Policy & Coverage Inquiries
Non-loss requests—such as checking deductible amounts, requesting proof-of-insurance ID cards, asking whether rental reimbursement endorsement is active, or confirming policy renewal dates—are `TIER_0` read-only inquiries (`abstain=false`, `requires_hitl=false`, `recommended_payout_usd=0.0`).
