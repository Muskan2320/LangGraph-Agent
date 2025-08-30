"""
COMMON MCP Server
- Internal abilities: parse_request_text, normalize_fields, add_flags_calculations,
  solution_evaluation, response_generation
"""
import os
from typing import Dict, Any
from mcp.server.fastmcp import FastMCP

# Optional Gemini bits; falls back if key missing or import fails
try:
    from google import genai
    from google.genai.types import GenerateContentConfig, Part
except Exception:
    genai = None
    GenerateContentConfig = Part = None

server = FastMCP("COMMON")  # <-- renamed

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY", "")
client = genai.Client(api_key=GEMINI_API_KEY) if (genai and GEMINI_API_KEY) else None

@server.tool()
def parse_request_text(text: str) -> Dict[str, Any]:
    if client:
        try:
            cfg = GenerateContentConfig(temperature=0.2)
            prompt = Part.from_text(
                f"Extract a concise problem summary and key hints from: {text}\n"
                "Return JSON with keys: problem_summary, hints"
            )
            out = client.models.generate_content(model=GEMINI_MODEL, config=cfg, contents=[prompt])
            return {"ok": True, "data": out.text}
        except Exception:
            pass
    return {"ok": True, "data": {"problem_summary": text[:160], "hints": []}}

@server.tool()
def normalize_fields(priority: str, ticket_id: str) -> Dict[str, Any]:
    p = (priority or "").strip().lower()
    norm_p = {"p0":"high", "p1":"high", "p2":"medium", "p3":"low"}.get(p, p.title())
    return {"ok": True, "data": {"priority": norm_p, "ticket_id": ticket_id.strip()}}

@server.tool()
def add_flags_calculations(priority: str) -> Dict[str, Any]:
    risk = "high" if priority.lower() in {"high","p0","p1"} else "normal"
    return {"ok": True, "data": {"sla_risk": risk}}

@server.tool()
def solution_evaluation(kb_hits: list, ask_answer: str|None=None) -> Dict[str, Any]:
    score = 60
    if kb_hits:
        score += 25
    if ask_answer:
        score += 10
    score = min(100, score)
    return {"ok": True, "data": {"score": score}}

@server.tool()
def response_generation(customer_name: str, solution_score: int, kb_hits: list, escalated: bool, ticket_id: str) -> Dict[str, Any]:
    if escalated:
        text = (
            f"Hi {customer_name},\n\n"
            f"We've escalated ticket {ticket_id} to a specialist. We'll update you shortly.\n\nThanks!"
        )
    else:
        summary = ""
        if kb_hits:
            top = kb_hits[0]
            summary = f"\n\nSuggested fix: {top.get('snippet','Check the KB article.')}"
        text = (
            f"Hi {customer_name},\n\n"
            f"We've found a likely solution for ticket {ticket_id}.{summary}\n\n"
            "If this doesn't resolve your issue, reply to this email."
        )
    return {"ok": True, "data": {"response_text": text}}

if __name__ == "__main__":
    server.run()
