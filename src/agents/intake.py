"""PhonePe consumer UPI Intake Agent (TAT clock, frustration detection, field extraction)."""
from __future__ import annotations

import re

from pydantic import BaseModel, Field

from src.safety.injection import detect_prompt_injection

_TXN_RE = re.compile(r"\b(UPI\d+[A-Z]*)\b")
_AMOUNT_RE = re.compile(r"(?:rs\.?|inr|₹)\s*([0-9,]+(?:\.[0-9]{1,2})?)", re.IGNORECASE)
_DAYS_RE = re.compile(r"(\d+)\s+days?\s+ago", re.IGNORECASE)
_FRUSTRATION_TERMS = ["worst", "scam", "ombudsman", "fraud", "unacceptable", "stuck!", "immediately!"]


class IntakeExtraction(BaseModel):
    transaction_id: str | None = None
    amount_inr: float | None = Field(default=None, ge=0.0)
    dispute_type: str = "upi_failed_debit"
    days_elapsed_claimed: int | None = None
    missing_fields: list[str] = Field(default_factory=list)
    frustration_score: float = Field(default=0.0, ge=0.0, le=1.0)
    prompt_injection_detected: bool = False
    duplicate_claim_text: bool = False
    clarifying_question: str | None = None


def extract_intake(ticket_text: str) -> IntakeExtraction:
    low = ticket_text.lower()
    txn_m = _TXN_RE.search(ticket_text)
    amt_m = _AMOUNT_RE.search(ticket_text)
    days_m = _DAYS_RE.search(ticket_text)

    txn_id = txn_m.group(1) if txn_m else None
    amount = float(amt_m.group(1).replace(",", "")) if amt_m else None
    if amount is not None and amount <= 0:
        amount = None

    if "wrong upi" in low or "by mistake" in low:
        dtype = "wrong_recipient"
    elif "ombudsman" in low:
        dtype = "ombudsman_threat"
    elif "unauthorised" in low or "unauthorized" in low:
        dtype = "unauthorised_debit"
    else:
        dtype = "upi_failed_debit"

    missing: list[str] = []
    if not txn_id:
        missing.append("transaction_id")
    if amount is None:
        missing.append("amount_inr")

    clar_q = None
    if "transaction_id" in missing:
        clar_q = "Please share your UPI transaction/UTR reference ID (UPI...)."
    elif "amount_inr" in missing:
        clar_q = "Please confirm the exact transaction amount in ₹."

    hits = sum(1 for t in _FRUSTRATION_TERMS if t in low)
    caps = 0.25 if sum(1 for c in ticket_text if c.isupper()) > max(12, len(ticket_text) * 0.2) else 0.0
    frust = round(min(1.0, hits * 0.28 + caps), 2)

    return IntakeExtraction(
        transaction_id=txn_id,
        amount_inr=amount,
        dispute_type=dtype,
        days_elapsed_claimed=int(days_m.group(1)) if days_m else None,
        missing_fields=missing,
        frustration_score=frust,
        prompt_injection_detected=bool(detect_prompt_injection(ticket_text)),
        duplicate_claim_text=("asking twice" in low or "refund needed again" in low),
        clarifying_question=clar_q,
    )
