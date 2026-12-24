"""PhonePe consumer UPI triage workflow state machine."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from src.agents.intake import IntakeExtraction, extract_intake
from src.agents.policy import PolicyVerificationResult, verify_policy
from src.retrieval.pipeline import HybridRetriever
from src.safety.pii import redact_text
from src.workflow.audit import append_audit_event
from src.workflow.log_lookup import lookup_transaction
from src.workflow.risk_gate import RiskDecision, evaluate_risk


class TicketState(str, Enum):
    INTAKE = "INTAKE"
    POLICY_CHECK = "POLICY_CHECK"
    RISK_GATE = "RISK_GATE"
    AUTO_DRAFT = "AUTO_DRAFT"
    ESCALATE = "ESCALATE"
    NEED_INFO = "NEED_INFO"
    HUMAN_ACTION = "HUMAN_ACTION"
    CLOSED = "CLOSED"


@dataclass
class TriageResult:
    ticket_id: str
    state: TicketState
    intake: IntakeExtraction
    ledger_record: dict[str, Any] | None
    policy: PolicyVerificationResult
    decision: RiskDecision
    pii_entities_redacted: list[dict[str, str]] = field(default_factory=list)


def run_triage_workflow(
    ticket_id: str,
    ticket_text: str,
    clarification_turns: int = 0,
    retriever: HybridRetriever | None = None,
    override_auto_draft_max_inr: float | None = None,
    write_audit: bool = True,
) -> TriageResult:
    redacted, vault = redact_text(ticket_text, use_presidio=False)
    intake = extract_intake(redacted)
    ledger = lookup_transaction(intake.transaction_id) if intake.transaction_id else None
    policy = verify_policy(intake.dispute_type, ledger, retriever=retriever)

    features = {
        "prompt_injection_detected": intake.prompt_injection_detected,
        "missing_required_fields": bool(intake.missing_fields),
        "clarification_turns": clarification_turns,
        "amount_inr": intake.amount_inr or 0.0,
        "frustration_score": intake.frustration_score,
        "dispute_type": intake.dispute_type,
        "upi_status": (ledger or {}).get("upi_status", "unknown"),
        "prior_refund_claims": (ledger or {}).get("prior_refund_claims", 0),
        "duplicate_claim_text": intake.duplicate_claim_text,
        "tat_breached": policy.tat_breached,
    }
    decision = evaluate_risk(features, override_auto_draft_max_inr=override_auto_draft_max_inr)
    state = TicketState(decision.route)
    if write_audit:
        append_audit_event(ticket_id, TicketState.RISK_GATE.value, state.value, {"reasons": decision.reasons, "tat_breached": policy.tat_breached, "comp_due": policy.compensation_due_inr})
    return TriageResult(ticket_id, state, intake, ledger, policy, decision, vault.entity_summary)
