# src/agent/orchestrator.py
from __future__ import annotations
import os, json
from typing import Dict, Any, List
from langgraph.graph import StateGraph, START, END

from .state_types import GraphState, InputState, OutputState
from .mcp_clients import MCPFacade

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ATLAS_PATH = os.getenv("ATLAS_SERVER_PATH", os.path.join(ROOT, "src", "servers", "atlas_server.py"))
COMMON_PATH = os.getenv("COMMON_SERVER_PATH", os.path.join(ROOT, "src", "servers", "common_server.py"))

# Global MCP facade
MCP = MCPFacade(ATLAS_PATH, COMMON_PATH)

# ---- helpers ---------------------------------------------------------------
def _first_text(payload: Dict[str, Any]) -> str:
    for c in payload.get("content", []):
        if c.get("type") == "text":
            return c.get("text", "")
    return ""

def _first_json(payload: Dict[str, Any]) -> Dict[str, Any]:
    # prefer true JSON content
    for c in payload.get("content", []):
        if c.get("type") == "json" and isinstance(c.get("data"), dict):
            return c["data"]
    # tolerate JSON-encoded text
    for c in payload.get("content", []):
        if c.get("type") == "text":
            t = c.get("text", "")
            if t and t.strip().startswith(("{", "[")):
                try:
                    val = json.loads(t)
                    # sometimes the tool returns {"ok":..., "data": {...}}
                    if isinstance(val, dict) and "data" in val and isinstance(val["data"], dict):
                        return val["data"]
                    if isinstance(val, dict):
                        return val
                except Exception:
                    pass
    return {}

# ---- nodes ----------------------------------------------------------------
def node_intake(state: GraphState) -> Dict[str, Any]:
    return {"logs": ["INTAKE: payload accepted"]}

def node_understand(state: GraphState) -> Dict[str, Any]:
    parsed = MCP.call("COMMON", "parse_request_text", text=state["query"])
    ents   = MCP.call("ATLAS",  "extract_entities",   text=state["query"])
    return {
        "normalized": {"parsed": _first_json(parsed) or _first_text(parsed)},
        "entities": _first_json(ents) or _first_text(ents),
        "logs": ["UNDERSTAND: parsed + entities"]
    }

def node_prepare(state: GraphState) -> Dict[str, Any]:
    norm   = MCP.call("COMMON", "normalize_fields", priority=state["priority"], ticket_id=state["ticket_id"])
    enrich = MCP.call("ATLAS",  "enrich_records",   ticket_id=state["ticket_id"], email=state["email"], priority=state["priority"])
    flags  = MCP.call("COMMON", "add_flags_calculations", priority=state["priority"])
    return {
        "normalized": _first_json(norm)   or _first_text(norm),
        "enriched":   _first_json(enrich) or _first_text(enrich),
        "flags":      _first_json(flags)  or _first_text(flags),
        "logs": ["PREPARE: normalized + enriched + flags"]
    }

def node_ask(state: GraphState) -> Dict[str, Any]:
    ask = MCP.call("ATLAS", "clarify_question", query=state["query"], missing=["order_id"])
    data = _first_json(ask)
    text = data.get("ask_prompt") if data else _first_text(ask)
    return {"ask_prompt": text, "logs": ["ASK: clarify prompt prepared"]}

def node_wait(state: GraphState) -> Dict[str, Any]:
    ans = MCP.call("ATLAS", "extract_answer", user_reply="Order ID: ABC123")
    data = _first_json(ans)
    text = data.get("ask_answer") if data else _first_text(ans)
    return {"ask_answer": text, "logs": ["WAIT: answer captured"]}

def node_retrieve(state: GraphState) -> Dict[str, Any]:
    kb = MCP.call("ATLAS", "knowledge_base_search", query=state["query"])
    data = _first_json(kb)
    kb_hits: List[Dict[str, Any]] = data.get("kb_hits", []) if isinstance(data, dict) else []
    return {"kb_hits": kb_hits, "logs": ["RETRIEVE: KB search done"]}

def node_decide(state: GraphState) -> Dict[str, Any]:
    score_resp = MCP.call("COMMON", "solution_evaluation",
                          kb_hits=state.get("kb_hits", []),
                          ask_answer=state.get("ask_answer"))
    data = _first_json(score_resp)
    score = int(data.get("score", 75)) if isinstance(data, dict) else 75
    escalated = score < 90
    return {"solution_score": score, "escalated": escalated, "logs": [f"DECIDE: score={score} escalated={escalated}"]}

def node_update(state: GraphState) -> Dict[str, Any]:
    escalated = state.get("escalated", False)
    status = "escalated" if escalated else "in_progress"

    upd = MCP.call("ATLAS", "update_ticket",
                   ticket_id=state["ticket_id"],
                   status=status,
                   fields={"score": state.get("solution_score", 0)})

    # Close only when we did not escalate (demonstrates both abilities)
    if not escalated:
        MCP.call("ATLAS", "close_ticket", ticket_id=state["ticket_id"])
        status = "closed"

    return {"update_result": upd, "logs": [f"UPDATE: status={status}"]}

def node_create(state: GraphState) -> Dict[str, Any]:
    resp = MCP.call(
        "COMMON", "response_generation",
        customer_name=state["customer_name"],
        solution_score=state.get("solution_score", 0),
        kb_hits=state.get("kb_hits", []),
        escalated=state.get("escalated", False),
        ticket_id=state["ticket_id"],
    )
    data = _first_json(resp)
    if isinstance(data, dict) and "response_text" in data:
        text = data["response_text"]
    else:
        # fallback: plain text
        text = _first_text(resp)
    return {"response_text": text, "logs": ["CREATE: response drafted"]}

def node_do(state: GraphState) -> Dict[str, Any]:
    actions = MCP.call("ATLAS", "execute_api_calls", ticket_id=state["ticket_id"],
                       actions=[{"type": "log_action", "note": "auto-processed"}])
    noti = MCP.call("ATLAS", "trigger_notifications",
                    email=state["email"], message=state.get("response_text",""))
    return {
        "actions_result": _first_json(actions) or _first_text(actions),
        "notifications_result": _first_json(noti) or _first_text(noti),
        "logs": ["DO: actions + notifications"]
    }

def node_complete(state: GraphState) -> Dict[str, Any]:
    payload = {
        "ticket_id": state["ticket_id"],
        "status": "closed" if not state.get("escalated") else "escalated",
        "solution_score": state.get("solution_score"),
        "escalated": state.get("escalated"),
        "response_text": state.get("response_text"),
        "kb_hits": state.get("kb_hits", []),
        "history": state.get("logs", []),
    }
    return {"final_payload": payload}

def build_graph():
    g = StateGraph(GraphState, input_schema=InputState, output_schema=OutputState)
    for name, fn in [
        ("INTAKE", node_intake),
        ("UNDERSTAND", node_understand),
        ("PREPARE", node_prepare),
        ("ASK", node_ask),
        ("WAIT", node_wait),
        ("RETRIEVE", node_retrieve),
        ("DECIDE", node_decide),
        ("UPDATE", node_update),
        ("CREATE", node_create),
        ("DO", node_do),
        ("COMPLETE", node_complete),
    ]:
        g.add_node(name, fn)
    g.add_edge(START, "INTAKE")
    g.add_edge("INTAKE", "UNDERSTAND")
    g.add_edge("UNDERSTAND", "PREPARE")
    g.add_edge("PREPARE", "ASK")
    g.add_edge("ASK", "WAIT")
    g.add_edge("WAIT", "RETRIEVE")
    g.add_edge("RETRIEVE", "DECIDE")
    g.add_edge("DECIDE", "UPDATE")
    g.add_edge("UPDATE", "CREATE")
    g.add_edge("CREATE", "DO")
    g.add_edge("DO", "COMPLETE")
    g.add_edge("COMPLETE", END)
    return g.compile()

def run_agent(input_payload: Dict[str, Any]) -> Dict[str, Any]:
    graph = build_graph()
    return graph.invoke(dict(input_payload))
