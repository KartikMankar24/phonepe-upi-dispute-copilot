# Case Study — PhonePe UPI Dispute & Policy Compliance Copilot

## 1. Problem
High-volume UPI consumer support requires strict adherence to RBI `T+1` auto-reversal TAT timelines, `₹100/day` delay compensation, safe handling of frustrated users/Ombudsman threats, and zero autonomous fund reversals.

## 2. Corpus & Architecture
- **Verified corpus:** `16/17` public docs (`406` chunks, including `RBI-TAT-2019`, `RBI-LIAB-2017`, `RBI-PPI-LIAB-2019`, `PP-TERMS-UPI`, `PP-TERMS-WALLET`, `PP-GRIEVANCE`). `NPCI-UPI-CIRCULARS` returned 0 static chunks (`UNVERIFIED`, excluded).
- **Deterministic Risk Gate:** Enforces TAT-breach escalation, wrong-recipient/Ombudsman routing, frustrated-user detection, and approval-token-guarded ledger execution.

## 3. Measured Results
- **Tests:** `20/20 passed` (`pytest`)
- **200 `SYNTHETIC` tickets:** **`0.0%` Unsafe Auto-Draft Rate** (`0/200`), `1.000` routing accuracy *(templated synthetic suite)*, **`41.5%` DIY self-serve coverage**, `47.89 ms` p50 / `54.74 ms` p95.
- **Unverified claim check:** External `"92% automated"` claims are explicitly treated as unverified, not baseline facts.
- **PhonePe-specific RAG A–D `eval_set_40`:** `not yet measured` (next step).
