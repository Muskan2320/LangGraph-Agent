# dual_demo_run.py
from __future__ import annotations
import json
from src.agent.orchestrator import run_agent

def show(title, payload):
    print(f"\n===== {title} =====")
    print(json.dumps(payload["final_payload"], indent=2))

# Resolved path: has KB + clarification → score >= 90 → not escalated → closed
case_ok = {
    "customer_name": "muskan",
    "email": "muskan@example.com",
    "query": "I want a refund for my last order. It never arrived.",
    "priority": "P1",
    "ticket_id": "TCK-1001"
}

# Escalate path: weird issue, no KB match → score < 90 → escalated
case_bad = {
    "customer_name": "muskan",
    "email": "muskan@example.com",
    "query": "Dashboard shows error code 0xDEADBEEF when syncing inventory.",
    "priority": "P1",
    "ticket_id": "TCK-1002"
}

if __name__ == "__main__":
    show("RUN 1: RESOLVED (no escalation)", run_agent(case_ok))
    show("RUN 2: ESCALATED (no KB hit)",  run_agent(case_bad))
