# LangGraph + MCP Customer Support Agent (Gemini-Optional)

**Langie** is a stage-based customer support agent built with **LangGraph** and **MCP**.
It models the workflow as 11 stages, persists state across them, and routes abilities to two MCP servers:

- **COMMON** (no external data; Gemini optional): parsing, normalization, scoring, response drafting  
- **ATLAS** (external interactions, mocked): entity extraction, enrichment, KB search, ticket updates, notifications

> **Gemini is optional**. If `GOOGLE_API_KEY` is not set, deterministic fallbacks are used.  
> Works on Windows/macOS/Linux. Uses MCP stdio per call (no ports to open).

---

## 🧩 Features
- 11 stages with state persistence and logs
- Deterministic flow + **non-deterministic DECIDE** (score → escalate if **score < 90**)
- MCP orchestration to **COMMON** and **ATLAS** servers
- Clean demo runs: **Resolved path** and **Escalated path**

---

## 🛠️ Prerequisites (free)
- Python 3.11+
- (Optional) Gemini API key from Google AI Studio if you want LLM features

---

## 🚀 Setup

> We recommend a venv named after the project.

### Windows (PowerShell)
```powershell
# unzip and cd into project folder first
py -m venv langgraph-mcp-cx-agent
.\langgraph-mcp-cx-agent\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:PYTHONPATH="src"

# Optional: use Gemini
# $env:GOOGLE_API_KEY="YOUR_GEMINI_KEY"
```

### macOS / Linux
```bash
# unzip and cd into project folder first
python3 -m venv langgraph-mcp-cx-agent
source langgraph-mcp-cx-agent/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
export PYTHONPATH=src

# Optional: use Gemini
# export GOOGLE_API_KEY="YOUR_GEMINI_KEY"
```

> **Note:** You do **not** need to start servers manually. The client spawns short-lived stdio servers per tool call.

---

## ▶️ Run a single demo (Resolved case)
```bash
# Windows PowerShell
$env:PYTHONPATH="src"
python demo_run.py

# macOS/Linux
export PYTHONPATH=src
python demo_run.py
```

**Expected:**  
- `solution_score ≥ 90`  
- `escalated: false`  
- `status: "closed"` (UPDATE calls `close_ticket` when not escalated)  
- `kb_hits` includes **Refund Policy**  
- Human-readable `response_text`

---

## ▶️ Run both scenarios (Resolved + Escalated)

We include `dual_demo_run.py` to show both paths in one run.

```bash
# Windows PowerShell
$env:PYTHONPATH="src"
python dual_demo_run.py

# macOS/Linux
export PYTHONPATH=src
python dual_demo_run.py
```

**RUN 1 (Resolved):** refund query + captured answer → score ≥ 90 → not escalated → **closed**  
**RUN 2 (Escalated):** odd/unknown query → no KB hit → score < 90 → **escalated**

---

## 🧱 How the 11 stages map

- **INTAKE** → accept payload  
- **UNDERSTAND** → `COMMON.parse_request_text`, `ATLAS.extract_entities`  
- **PREPARE** → `COMMON.normalize_fields`, `ATLAS.enrich_records`, `COMMON.add_flags_calculations`  
- **ASK / WAIT** → `ATLAS.clarify_question` → `ATLAS.extract_answer`  
- **RETRIEVE** → `ATLAS.knowledge_base_search` *(top-1)*  
- **DECIDE (non-deterministic)** → `COMMON.solution_evaluation`; **escalate if score < 90**  
- **UPDATE** → `ATLAS.update_ticket`; if **not escalated** then `ATLAS.close_ticket`  
- **CREATE** → `COMMON.response_generation`  
- **DO** → `ATLAS.execute_api_calls`, `ATLAS.trigger_notifications`  
- **COMPLETE** → output final structured payload

---

## 🧠 Scoring & Escalation Policy
- Base score: 60  
- +25 if there’s a relevant **KB hit**  
- +10 if we captured a clarification **answer** (ASK/WAIT)  
- **Escalate if score < 90**  
- When **not escalated**, UPDATE also calls **`close_ticket`**

You can tweak weights in `src/servers/common_server.py` → `solution_evaluation`.

---

## 🧰 Project Structure
```
src/
  agent/
    state_types.py        # shared graph state schemas
    orchestrator.py       # graph, nodes, scoring, update/close logic
    mcp_clients.py        # stdio client that spawns short-lived servers
  servers/
    common_server.py      # Gemini-optional tools (parsing, scoring, response)
    atlas_server.py       # mocked external tools (KB, ticketing, notify)
config/
  agent_config.yaml       # stage → ability → server map
demo_run.py               # resolved path demo
dual_demo_run.py          # resolved + escalated demo
```

---

## 🔌 Gemini Optional
- If `GOOGLE_API_KEY` is **unset**, COMMON tools fall back to deterministic logic.
- If set, `parse_request_text` and `response_generation` can use Gemini (`gemini-1.5-flash`).

---

## 📦 Submission Checklist
- GitHub repo link (this code)  
- Short demo video link showing:
  - Stage modeling
  - State persistence (inspect `history` in final payload)
  - Two runs: resolved (closed) and escalated  
- Latest resume attached  
- Email sent to:  
  `santosh.thota@analytos.ai` (To)  
  `shashwat.shlok@analytos.ai`, `sasidhar.sunkesula@analytos.ai` (Cc)  
  Subject: `Lang Graph Agent Task – <Your Name>`

---

## 🧯 Troubleshooting 
- **Connection closed (Windows):** ensure `PYTHONPATH=src` is set in the same shell; our client uses `sys.executable` to spawn the servers inside your venv.  
- **Gemini errors:** unset `GOOGLE_API_KEY` to use fallbacks or ensure model/key are correct.  
- **Import issues:** activate venv and `pip install -r requirements.txt` again.

Happy shipping!
