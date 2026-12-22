# Retail Domain Pack — Problem Statement & Unit Economics

## 1. Business Context
An omnichannel retailer processes **2,000,000+ monthly order exceptions, return/refund requests, and catalog attribute anomalies** across web, mobile app, and marketplace feeds.

## 2. High-Value Problem
- Triage order exceptions (late/missing shipment, damaged-in-transit, wrong item, refund dispute, suspected returns fraud / wardrobing, catalog mismatch, routine order status).
- Compute **exact deterministic refund & return-abuse risk math** (refund ceiling, restocking fee, return-abuse score from return ratio & account age) in pure Python.
- Enforce **hard `TIER_2` HITL locks** for refunds `>= $250`, suspected returns fraud (`score >= 0.65`), chargeback disputes, and permanent account bans.

## 3. Public Benchmark Basis
Inspired by `Amazon Reviews 2023` & `Kaggle E-Commerce Returns`, packaged as 100 cases (80 baseline + 20% chaos: PII, prompt injection, ambiguous evidence).
