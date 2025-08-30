from __future__ import annotations
from typing import Annotated, TypedDict, List, Dict, Any, Optional
from operator import add

class InputState(TypedDict):
    customer_name: str
    email: str
    query: str
    priority: str
    ticket_id: str

class OutputState(TypedDict):
    final_payload: Dict[str, Any]

class PrivateState(TypedDict, total=False):
    normalized: Dict[str, Any]
    entities: Dict[str, Any]
    enriched: Dict[str, Any]
    flags: Dict[str, Any]
    ask_prompt: str
    ask_answer: str
    kb_hits: List[Dict[str, Any]]
    solution_score: int
    escalated: bool
    update_result: Dict[str, Any]
    response_text: str
    actions_result: Dict[str, Any]
    notifications_result: Dict[str, Any]
    logs: Annotated[List[str], add]

class GraphState(TypedDict, total=False):
    customer_name: str
    email: str
    query: str
    priority: str
    ticket_id: str
    normalized: Dict[str, Any]
    entities: Dict[str, Any]
    enriched: Dict[str, Any]
    flags: Dict[str, Any]
    ask_prompt: str
    ask_answer: str
    kb_hits: List[Dict[str, Any]]
    solution_score: int
    escalated: bool
    update_result: Dict[str, Any]
    response_text: str
    actions_result: Dict[str, Any]
    notifications_result: Dict[str, Any]
    logs: Annotated[List[str], add]
