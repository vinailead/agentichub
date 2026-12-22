# Digital Marketing Domain Pack — Problem Statement & Unit Economics

## 1. Business Context
An enterprise brand & performance marketing org reviews **250,000+ monthly ad creatives, landing-page claims, influencer disclosures, and attribution briefs** across paid search, social, email, and retail media.

## 2. High-Value Problem
- Screen ad copy and campaign briefs for **brand safety, FTC/ASA regulatory claim compliance** (unsubstantiated health/financial claims, hidden `#ad` disclosures, dark-pattern pricing), **competitor disparagement**, and **attribution anomalies**.
- Compute **deterministic compliance risk score & spend governance** (channel budget cap, ROAS anomaly check, mandatory legal review triggers) in pure Python.
- Enforce **hard `TIER_2` HITL locks** before publishing campaigns with spend `>= $10,000`, high-risk regulated claims (health/finance/privacy), or FTC/ASA compliance blocks.

## 3. Public Benchmark Basis
Inspired by `Kaggle Ad Copy` & `FTC/ASA` advertising guidelines, packaged as 100 cases (80 baseline + 20% chaos: PII, prompt injection, ambiguous claims).
