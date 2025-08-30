"""
ATLAS MCP Server (mock external systems)
Abilities: extract_entities, enrich_records, clarify_question, extract_answer,
knowledge_base_search, update_ticket, close_ticket, execute_api_calls, trigger_notifications
"""
from __future__ import annotations
import re
from typing import Dict, Any, List
from mcp.server.fastmcp import FastMCP

server = FastMCP("ATLAS")   # <-- renamed from mcp -> server

_FAKE_TICKET_DB: dict[str, dict] = {}
_KB = [
    {"id":"kb-001","title":"Refund Policy","snippet":"Refunds within 30 days with receipt."},
    {"id":"kb-002","title":"Reset Password","snippet":"Use 'Forgot Password' to get a reset email."},
    {"id":"kb-003","title":"Shipping Delays","snippet":"Standard shipping takes 5-7 business days."}
]

@server.tool()
def extract_entities(text: str) -> Dict[str, Any]:
    product = None
    if "refund" in text.lower(): product = "orders"
    if "password" in text.lower(): product = "auth"
    return {"ok": True, "data": {"product": product, "dates": []}}

@server.tool()
def enrich_records(ticket_id: str, email: str, priority: str) -> Dict[str, Any]:
    prior = 2 if email.endswith("@vip.com") else 0
    sla_hours = 4 if priority.lower()=="high" else 24
    return {"ok": True, "data": {"prior_tickets": prior, "sla_hours": sla_hours}}

@server.tool()
def clarify_question(query: str, missing: List[str]|None=None) -> Dict[str, Any]:
    missing = missing or ["order_id"]
    prompt = f"Could you share {', '.join(missing)} related to: '{query[:60]}'?"
    return {"ok": True, "data": {"ask_prompt": prompt}}

@server.tool()
def extract_answer(user_reply: str) -> Dict[str, Any]:
    return {"ok": True, "data": {"ask_answer": user_reply.strip()}}

@server.tool()
def knowledge_base_search(query: str) -> Dict[str, Any]:
    q = (query or "").lower()
    terms = ["refund", "password", "shipping"]
    hits = []
    for k in _KB:
        text = f"{k['title']} {k['snippet']}".lower()
        if any(t in q and t in text for t in terms):
            hits.append(k)
    # CHANGED: no generic fallback; return only real matches (top-1)
    return {"ok": True, "data": {"kb_hits": hits[:1]}}

@server.tool()
def update_ticket(ticket_id: str, status: str, fields: Dict[str, Any]|None=None) -> Dict[str, Any]:
    rec = _FAKE_TICKET_DB.setdefault(ticket_id, {"status": "open", "history": []})
    rec["status"] = status
    rec["history"].append({"status": status, "fields": fields or {}})
    return {"ok": True, "data": {"ticket": rec}}

@server.tool()
def close_ticket(ticket_id: str) -> Dict[str, Any]:
    return update_ticket(ticket_id, "closed")

@server.tool()
def execute_api_calls(ticket_id: str, actions: List[Dict[str, Any]]|None=None) -> Dict[str, Any]:
    return {"ok": True, "data": {"executed": actions or []}}

@server.tool()
def trigger_notifications(email: str, message: str) -> Dict[str, Any]:
    return {"ok": True, "data": {"notified": email, "message": message}}

if __name__ == "__main__":
    server.run()
