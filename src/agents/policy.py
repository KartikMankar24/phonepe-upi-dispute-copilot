"""PhonePe Policy Verification Agent with TAT-clock calculation & Ombudsman routing."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.retrieval.pipeline import HybridRetriever

_QUERY_MAP = {
    "upi_failed_debit": "RBI/2019-20/67 UPI auto reversal T + 1 day compensation 100 per day",
    "wrong_recipient": "PhonePe UPI terms wrong recipient transfer dispute grievance",
    "ombudsman_threat": "PhonePe grievance redressal policy RBI ombudsman escalation",
    "unauthorised_debit": "RBI/2017-18/15 limiting liability unauthorised transaction three working days",
}


@dataclass
class PolicyVerificationResult:
    citation_label: str
    retrieval_confidence: float
    tat_breached: bool
    compensation_due_inr: float
    owner_hint: str  # TPAP_DIY | BENEFICIARY_BANK | OMBUDSMAN_ESCALATION


def verify_policy(
    dispute_type: str,
    ledger_record: dict[str, Any] | None,
    retriever: HybridRetriever | None = None,
) -> PolicyVerificationResult:
    active_ret = retriever
    if active_ret is None:
        active_ret = HybridRetriever()
        active_ret.load_index(load_dense=True)

    chunks, _ = active_ret.retrieve(_QUERY_MAP.get(dispute_type, _QUERY_MAP["upi_failed_debit"]), mode="C", top_k=3)
    if not chunks:
        return PolicyVerificationResult("Cannot verify in policy — escalate to specialist", 0.0, False, 0.0, "OMBUDSMAN_ESCALATION")

    top = chunks[0]
    conf = round(min(1.0, float(top.score) / 0.045), 4)
    days_elapsed = int((ledger_record or {}).get("days_elapsed", 0))
    permitted = int((ledger_record or {}).get("permitted_tat_days", 1))
    breached = days_elapsed > permitted
    comp = float((days_elapsed - permitted) * 100) if breached and dispute_type == "upi_failed_debit" else 0.0

    if dispute_type == "ombudsman_threat" or days_elapsed >= 30:
        owner = "OMBUDSMAN_ESCALATION"
    elif dispute_type == "wrong_recipient" or breached:
        owner = "BENEFICIARY_BANK"
    else:
        owner = "TPAP_DIY"

    return PolicyVerificationResult(f"[{top.doc_id} §{top.section}, p.{top.page}]", conf, breached, comp, owner)
