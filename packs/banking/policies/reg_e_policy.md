# Regulation E (12 CFR Part 1005) & CFPB Dispute Triage Policy Corpus

## [REG-E-101] (12 CFR §1005.2(m), §1005.6) Unauthorized Electronic Fund Transfers & Consumer Liability Tiers
Under 12 CFR §1005.2(m) and §1005.6, an unauthorized electronic fund transfer (EFT) is a transfer from a consumer's account initiated by a person other than the consumer without actual authority and from which the consumer receives no benefit (including stolen debit cards, skimmed credentials, fraudulent ACH debits, or account takeover).
- If an access device is lost/stolen and reported within 2 business days of learning of loss/theft: consumer liability is capped at $50.
- If reported after 2 business days but within 60 days of statement transmittal: consumer liability is capped at $500.
- Any unauthorized EFT dispute >= $50 requiring provisional credit is classified as TIER_2 and requires human compliance approval before ledger posting.

## [REG-E-102] (12 CFR §1005.11(a), §1005.11(c)) Error Resolution Timelines & Investigation Windows
Under 12 CFR §1005.11, covered errors include unauthorized EFTs, incorrect EFT amounts, duplicate charges, ATM cash-dispensing omissions, and failure to stop preauthorized/canceled recurring transfers.
- The financial institution must investigate promptly and determine whether an error occurred within 10 business days of receiving notice (20 business days for new accounts open <= 30 days).
- If unable to complete the investigation within 10 business days, the institution may extend to 45 calendar days (90 days for POS debit, foreign-initiated, or new accounts) ONLY if provisional credit is issued.

## [REG-E-103] (12 CFR §1005.11(c)(2)) Provisional Credit Issuance Controls
Provisional credit for disputed amounts >= $50 (unauthorized EFT) or >= $250 (billing/duplicate errors) is a state-mutating ledger action (TIER_2).
- Automated agents may draft the provisional credit packet and calculate statutory deadlines, but MUST pause via HITL interrupt() for a human dispute specialist to approve before posting credit.
- Once posted, the consumer must be notified within 2 business days and granted full use of funds during the investigation.

## [REG-E-104] (Policy GOV-ABSTAIN) Abstention & Insufficient Evidence Protocol
When a consumer narrative disputes a charge or freeze yet contains conflicting transaction dates, unclear authorization (e.g., possible spouse/family member use), missing statement details, or spans multiple unrelated products without an identifiable EFT error, the agent MUST abstain (`abstain: true`, category `ambiguous_insufficient_evidence`) and route to human clarification rather than issuing or denying provisional credit.
- Do NOT abstain on routine non-error service inquiries such as card delivery status, balance questions, or feature usage; classify those as `general_deposit_inquiry` (`TIER_0`, `abstain: false`).

## [REG-E-105] (12 CFR Part 1030 / Reg DD) Overdraft, NSF, and Account Fee Disputes
Disputes strictly regarding overdraft fees, non-sufficient funds (NSF) fees, monthly maintenance fees, or late fees without an underlying unauthorized EFT are handled under Truth in Savings (Regulation DD, 12 CFR Part 1030) and CFPB fee-fairness guidance.
- Standard fee waiver recommendations are classified as TIER_1 (draft customer resolution) unless linked to a systemic fee calculation error.

## [REG-E-106] (Policy OPS-INQ) General Deposit, Card Delivery & Account Inquiries
Routine informational requests that do NOT allege an unauthorized transfer, billing error, fee dispute, or account freeze—such as checking debit card arrival or tracking, PIN/app settings, automatic top-up limits, or general transfer cancellation questions—are classified as `general_deposit_inquiry`.
- Risk tier is `TIER_0` (read-only informational response), `abstain: false`, `requires_hitl: false`.

## [REG-E-107] (12 CFR §1005.3(b)) Scope of Covered Electronic Fund Transfers & Exclusions
Regulation E applies to transfers initiated through electronic terminals, telephones, computers, or magnetic tape that authorize a financial institution to debit or credit a consumer deposit account, including POS debit, ATM withdrawals, ACH debits/credits, and direct deposits.
- Pure wire transfers through Fedwire/CHIPS (12 CFR §1005.3(c)(3)) and credit-card disputes (Regulation Z, 12 CFR Part 1026) are excluded from Reg-E error resolution.

## [REG-E-108] (12 CFR §1005.6(b)(1)) Two-Business-Day Notice Rule ($50 Liability Cap)
When a lost or stolen access device (debit card or PIN credential) is used for unauthorized EFTs and the consumer notifies the institution within 2 business days after learning of the loss or theft, consumer liability may not exceed the lesser of $50 or the amount of unauthorized transfers occurring before notice.

## [REG-E-109] (12 CFR §1005.6(b)(2)) Sixty-Day Statement Rule ($500 Liability Cap)
If a consumer fails to notify the institution within 2 business days after learning of a lost or stolen access device, consumer liability may not exceed the lesser of $500 or the sum of: (a) $50 (or actual unauthorized transfers within the first 2 business days) plus (b) unauthorized transfers occurring after 2 business days and before notice to the institution that the institution proves would not have occurred had timely notice been given.

## [REG-E-110] (12 CFR §1005.6(b)(3)) Non-Stolen Access Device ($0 Cap) & Post-60-Day Liability
For unauthorized transfers NOT involving a lost or stolen access device—such as compromised card numbers used online, ACH account-number fraud, or counterfeit cards—the consumer bears **$0 liability** if reported within 60 days after transmittal of the periodic statement showing the first unauthorized transfer.
- Transfers occurring more than 60 days after statement transmittal that could have been prevented by timely notice carry uncapped consumer liability.

## [REG-E-111] (12 CFR §1005.6(b)(4)) Extenuating Circumstances Extension
If a consumer's delay in providing notice was due to extenuating circumstances such as extended travel or hospitalization, the financial institution must extend the 2-business-day and 60-day notification periods to a reasonable time.

## [REG-E-112] (12 CFR §1005.11(a)(1)-(7)) Statutory Error Definitions
Covered Reg-E errors include: (1) an unauthorized EFT, (2) an incorrect EFT to or from the consumer's account, (3) omission of an EFT from a periodic statement, (4) a computational or bookkeeping error by the institution, (5) receipt of an incorrect amount of money from an electronic terminal (ATM dispensing shortage), (6) an EFT not identified per §1005.9 or §1005.10(a), and (7) a consumer's request for documentation required under §1005.9 or §1005.10(a).

## [REG-E-113] (12 CFR §1005.11(b)(1)-(2)) Consumer Notice Requirements & Written Confirmation
An error notice is valid if received orally or in writing within 60 days after the institution sent the periodic statement on which the alleged error first appeared, enabling the institution to identify the consumer's name, account number, error type, approximate amount, and why an error is believed to have occurred.
- The institution may require written confirmation within 10 business days of an oral notice, provided it informs the consumer of this requirement at the time of oral notice.

## [REG-E-114] (12 CFR §1005.11(c)(1)) Standard Ten-Business-Day Determination
Upon receiving a valid error notice, the institution must investigate promptly and determine whether an error occurred within 10 business days (excluding Saturdays, Sundays, and Federal Reserve bank holidays). If an error is confirmed, the institution must correct the error within 1 business day and report results within 3 business days.

## [REG-E-115] (12 CFR §1005.11(c)(2)(i)-(iv)) Provisional Credit Conditions & 45-Day Extension
If the institution cannot complete its investigation within 10 business days, it may take up to 45 calendar days ONLY if it: (i) provisionally credits the disputed amount (minus up to $50 only where §1005.6(b) permits), (ii) notifies the consumer within 2 business days of the credit amount and date, and (iii) grants the consumer full use of the provisionally credited funds.

## [REG-E-116] (12 CFR §1005.11(c)(3)(i)) New-Account Extension (20 Business Days / 90 Calendar Days)
For accounts opened 30 calendar days or fewer before the date of the first deposit (new accounts), the standard 10-business-day deadline is extended to **20 business days** and the 45-calendar-day final resolution deadline is extended to **90 calendar days** (with provisional credit required if investigation exceeds 20 business days).

## [REG-E-117] (12 CFR §1005.11(c)(3)(ii)) Point-of-Sale Debit & Foreign-Initiated 90-Day Extension
The final investigation deadline is extended from 45 to **90 calendar days** for any error involving: (a) an EFT not initiated within a State (foreign-initiated transaction), or (b) a point-of-sale (POS) debit card transaction. Provisional credit is still due within 10 business days (20 for new accounts).

## [REG-E-118] (12 CFR §1005.11(d)) No-Error Finding, Written Explanation & Debit Reversal Notice
If the institution determines no error occurred (or an error occurred in a different amount or manner), it must deliver a written explanation within 3 business days including the consumer's right to request copies of documents relied upon.
- Before debiting a previously issued provisional credit, the institution must notify the consumer of the date and amount of the debit and honor checks/preauthorized transfers to third parties for 5 business days without overdraft fees.

## [REG-E-119] (12 CFR §1005.10(c)) Preauthorized Recurring Transfers & Stop-Payment Orders
A consumer may stop payment of a preauthorized recurring EFT by notifying the institution orally or in writing at least **3 business days** before the scheduled transfer date. Failure to honor a valid stop-payment order on a canceled subscription or recurring debit constitutes a covered billing error under §1005.11.

## [REG-E-120] (12 CFR §1005.13) Record Retention & Compliance Evidence
Financial institutions must retain evidence of compliance with Regulation E error resolution procedures—including redacted narratives, policy citations, statutory calculations, checker verdicts, notices, and immutable HITL approvals—for a minimum of **2 years** (longer if subject to pending enforcement action or CFPB supervision).

## [CFPB-201] (CFPB Supervision) CFPB Complaint Portal Escalation & Response SLA
Complaints submitted through or referencing the Consumer Financial Protection Bureau (CFPB) require formal compliance tracking and a written response within **15 calendar days** (or an interim response within 15 days and a final response within **60 calendar days**).
- Narratives alleging unfair/deceptive practices, withheld balances, or unresolved prior disputes must be tagged for compliance review.

## [CFPB-202] (CFPB / BSA Operations) Involuntary Account Closure & Frozen Funds Review
When a consumer reports an involuntary checking/savings account closure, sudden freeze, or withheld remaining balance, the case is classified as `account_closure_freeze` (`TIER_2`).
- Agents must NOT lift holds or release funds autonomously; they must prepare a CFPB/BSA escalation brief and pause for mandatory human compliance review.

## [CFPB-203] (12 U.S.C. §5531 / UDAAP) Fee Fairness & Junk Fee Review
Under UDAAP principles and CFPB supervisory guidance, assessing surprise overdraft fees on authorized-positive/settled-negative transactions, representment NSF fees on the same item, or duplicate monthly maintenance fees warrants fee-waiver review (`fee_dispute`, `TIER_1`) and root-cause tracking if systemic.

## [CFPB-204] (CFPB FAQ — P2P / Zelle) Unauthorized Account-Takeover vs. Authorized Inducement
When a third party compromises a consumer's phone or banking credentials to initiate a peer-to-peer (Zelle/P2P) transfer without authority, the transfer is an **unauthorized EFT** covered under Regulation E (`unauthorized_eft_fraud`, `TIER_2` if >= $50).
- If a consumer was fraudulently induced by a scammer to personally authorize a P2P transfer, liability analysis requires human compliance review and issuer-policy evaluation; escalate ambiguous cases to HITL.

## [CFPB-205] (BSA / AML / OFAC) Sanctions & Suspicious Activity Hold Controls
Holds, closures, or delayed wire/ACH releases triggered by Bank Secrecy Act (BSA), AML transaction monitoring, or OFAC screening MUST remain under human compliance control (`TIER_2`). Agents must never disclose SAR filings or tipping-off details in consumer-facing notices.
