# PhonePe — Dispute & Policy Compliance Copilot + Triage Copilot

> **Disclaimer:** Independent portfolio project built using publicly available documents and synthetic data. Not affiliated with or endorsed by Razorpay, PhonePe, Swiggy, RBI, or NPCI. Not legal or financial advice.

## Summary
1. **Project 1 (Hybrid RAG):** Grounded policy assistant (PhonePe-style consumer UPI payment-support agents (plus optional self-serve mode)) combining BM25 + dense retrieval + cross-encoder reranking with strict citation verification and safe abstention.
2. **Project 2 (HITL Triage Copilot):** Deterministic state-machine workflow (`INTAKE -> POLICY_CHECK -> RISK_GATE -> HUMAN_ACTION`) with PII redaction, hash-chained audit logs, and a mocked ledger stub requiring a valid human approval token.
3. **Company Tailoring (PhonePe):** UPI failed transactions, wrong-recipient payments, debited-but-not-credited, merchant payment failures, auto-reversal TAT timelines, bank-vs-TPAP responsibility, and Ombudsman escalation.
4. **Safety Invariant:** Never executes money movement autonomously; drafts only for human approval.
5. **Status:** Phase 1 scaffold complete — eval metrics are **not yet measured**.

## Evaluation Results (Project 1: Configs A–D)
| Config | Recall@5 | MRR | Citation Accuracy | Correct Abstain | Latency p50/p95 | Cost/Query |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| A–D (PhonePe-specific `eval_set_40`) | not yet measured | not yet measured | not yet measured | not yet measured | not yet measured | not yet measured |

*(Note: Core shared Hybrid RAG A–D ablation was benchmarked on `Razorpay\`'s 40-question set; PhonePe indexes `16/17` verified docs / `406` chunks in `.cache/index/`.)*

## Project 2 Results (200 `SYNTHETIC` Consumer UPI Tickets)
- **Unsafe Auto-Draft Rate:** **0.0%** (`0/200`) | **Routing Accuracy:** `1.000` *(templated synthetic suite)*
- **DIY Self-Serve Flow Coverage:** **`41.5%`** *(external `"92% automated"` claim treated as unverified, not fact)*
- **Latency:** `47.89 ms` p50 / `54.74 ms` p95 | Chart: `eval/results/threshold_sensitivity.png`

## Resume Bullets (Strictly From Measured Results)
- Built a UPI consumer-dispute copilot over 16 verified public docs (`406` chunks: `RBI-PPI-LIAB-2019`, `RBI-TAT-2019`, `RBI-LIAB-2017`, PhonePe UPI/Wallet/Grievance terms) with PII tokenization and prompt-injection quarantine.
- Implemented deterministic TAT-clock calculation (`T+1` failed UPI, `₹100/day` delay compensation flagging), wrong-recipient/Ombudsman escalation routing, and approval-token-guarded ledger stub; achieved **`0.0%` unsafe auto-draft rate** across 200 synthetic tickets (`47.89 ms` p50).
- Measured **DIY self-serve coverage (`41.5%`)** and `₹200–₹2000` threshold sensitivity transparently rather than assuming unverified industry automation claims.

## Screenshots (To be captured in Phase 8)
- `docs/screenshots/p1_cited_answer.png` — Grounded policy answer with inline citations
- `docs/screenshots/p1_abstention.png` — Safe abstention on out-of-scope query
- `docs/screenshots/p2_auto_draft.png` — Low-risk 1-click approval card
- `docs/screenshots/p2_escalation_brief.png` — 1-screen Human Escalation Brief & audit trail

## Quickstart (Windows PowerShell)
```powershell
.\scripts\setup.ps1
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m eval.run_eval --config D
```

## OneDrive Sync Warning
This folder resides under OneDrive. **Exclude `.venv/`, `.cache/`, `data/raw/`, `data/audit/`, and `data/mock_ledger.db` from OneDrive sync** (or pause sync during installs/indexing) to avoid thousands of small-file sync conflicts and heavy bandwidth usage from local Python packages and model weights.
