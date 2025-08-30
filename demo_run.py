from __future__ import annotations
import json
from src.agent.orchestrator import run_agent

if __name__ == "__main__":
    sample = {
        "customer_name": "muskan",
        "email": "muskan@example.com",
        "query": "I want a refund for my last order. It never arrived.",
        "priority": "P1",
        "ticket_id": "TCK-1001"
    }
    
    out = run_agent(sample)
    fp = out["final_payload"]
    
    print("\n===== FINAL PAYLOAD =====")
    print(
        f"[summary] ticket={fp['ticket_id']} "
        f"score={fp['solution_score']} escalated={fp['escalated']} "
        f"status={fp['status']} kb_hits={len(fp.get('kb_hits', []))}"
    )
    print(json.dumps(fp, indent=2))
