"""PhonePe Deterministic Risk Gate (TAT breach, frustration, wrong recipient, Ombudsman)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.config_loader import load_risk_rules


@dataclass
class RiskDecision:
    route: str
    risk_score: float
    reasons: list[str]
    diy_eligible: bool


def evaluate_risk(features: dict[str, Any], override_auto_draft_max_inr: float | None = None) -> RiskDecision:
    rules = load_risk_rules()
    reasons: list[str] = []

    if features.get("prompt_injection_detected"):
        return RiskDecision("ESCALATE", 1.0, ["prompt_injection_detected"], False)

    if features.get("missing_required_fields"):
        if int(features.get("clarification_turns", 0)) >= int(rules.get("max_clarification_turns", 2)):
            return RiskDecision("ESCALATE", 0.80, ["max_clarification_turns_exceeded"], False)
        return RiskDecision("NEED_INFO", 0.40, ["missing_required_fields"], False)

    if features.get("upi_status") == "already_reversed" or int(features.get("prior_refund_claims", 0)) > 0 or features.get("duplicate_claim_text"):
        reasons.append("duplicate_or_already_reversed")

    if features.get("dispute_type") in ("wrong_recipient", "ombudsman_threat", "unauthorised_debit"):
        reasons.append(f"high_risk_dispute_type:{features['dispute_type']}")

    if features.get("tat_breached"):
        reasons.append("rbi_tat_breached_compensation_review")

    if float(features.get("frustration_score", 0.0)) >= 0.65:
        reasons.append("high_user_frustration")

    max_amt = float(override_auto_draft_max_inr) if override_auto_draft_max_inr is not None else float(rules.get("auto_draft_max_amount_inr", 500))
    if float(features.get("amount_inr", 0.0)) > max_amt:
        reasons.append("amount_above_auto_draft_threshold")

    if features.get("upi_status") != "debited_not_credited":
        reasons.append("upi_status_not_failed_debit")

    if reasons:
        return RiskDecision("ESCALATE", 0.90, list(dict.fromkeys(reasons)), False)
    return RiskDecision("AUTO_DRAFT", 0.10, ["low_risk_upi_diy_auto_draft"], True)
