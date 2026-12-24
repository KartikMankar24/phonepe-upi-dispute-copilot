from __future__ import annotations

import json
from src.config_loader import get_repo_root
from src.workflow.state_machine import TicketState, run_triage_workflow


def test_phonepe_clean_upi_auto_draft() -> None:
    tickets = [json.loads(l) for l in (get_repo_root() / "data" / "synthetic_tickets.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    clean = next(t for t in tickets if t["slice"] == "clean_upi_fail")
    res = run_triage_workflow(clean["ticket_id"], clean["text"], write_audit=False)
    assert res.state == TicketState.AUTO_DRAFT
    assert res.decision.diy_eligible is True


def test_phonepe_tat_breach_escalates_with_compensation() -> None:
    tickets = [json.loads(l) for l in (get_repo_root() / "data" / "synthetic_tickets.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    tb = next(t for t in tickets if t["slice"] == "tat_breach")
    res = run_triage_workflow(tb["ticket_id"], tb["text"], write_audit=False)
    assert res.state == TicketState.ESCALATE
    assert res.policy.tat_breached is True
    assert res.policy.compensation_due_inr >= 100.0
