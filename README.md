# Autonomous IT Ops Resolver

A deterministic, multi-agent IT Operations incident resolver built with LangGraph, FastAPI, Qdrant, and Streamlit. It triages incoming support tickets against internal IT-Ops runbooks (SOPs), inspects live infrastructure state via read-only SQL and MCP tools, and pauses for Human-in-the-Loop (HITL) approval before executing production-mutating actions.

## Problem Statement

Most LLM agent demos either execute destructive tool calls without safeguards or burn tokens in open-ended supervisor loops. In real IT operations, incident resolution follows a strict sequence:

1. Block off-topic or prompt-injected inputs before touching internal tools.
2. Retrieve the exact Standard Operating Procedure (SOP) / runbook for the incident.
3. Verify server or user state against operational databases.
4. Auto-remediate low-risk issues, but pause and require explicit operator approval before restarting production servers or resetting credentials.

This project enforces that workflow as a compiled LangGraph state machine with persistent SQLite checkpointing.

## Architecture

![Workflow Architecture](graph_architecture.png)

### Execution Flow (`src/graph.py`)

1. **`intake_gate`**: Runs prompt-injection detection (`detect_prompt_injection`), escapes XML tags (`escape_xml`), and classifies the ticket using a structured LLM gate (`InitialDecision`). Non-IT or malicious inputs exit immediately to `END` with zero downstream tool calls.
2. **`runbook_agent`**: Queries Qdrant using hybrid search (dense Ollama embeddings + sparse `Qdrant/bm25` via FastEmbed) and reranks candidate SOPs locally with a `sentence-transformers` `CrossEncoder`.
3. **`sql_agent`**: Investigates the affected server, user, or ticket record using read-only SQLite queries (`src/tools/sql_tools.py`) and FastMCP telemetry (`src/mcp_server.py`, `src/mcp_client.py`).
4. **`ops_agent`**: Synthesizes runbook evidence and diagnostic findings into a structured `proposed_action` (`restart_server`, `reset_user_password`, `escalate`, or `none`) along with a `requires_hitl` flag.
5. **`hitl_approval`**:
   - If the action is `escalate` or `none`, execution terminates cleanly.
   - If `requires_hitl` is `False`, execution proceeds directly to `execute_node`.
   - If `requires_hitl` is `True`, the graph triggers `langgraph.types.interrupt(...)` and persists state to `SqliteSaver` (`checkpoints.db`), waiting for `Command(resume="approved" | "rejected")`.
6. **`execute_node`**: Runs the approved remediation (`restart_server` or `reset_user_password`), updates the ticket status to `resolved` in `it_ops.db`, and records whether it was approved by `human_admin` or `auto`.

## Tech Stack

| Layer | Technology |
|---|---|
| Orchestration & State | LangGraph (`StateGraph`, `interrupt`, `Command`, `SqliteSaver`) |
| LLM Inference | Groq (`langchain-groq`) with Pydantic structured outputs |
| Hybrid Vector Search | Qdrant (`langchain-qdrant`), Ollama Embeddings (dense), FastEmbed `Qdrant/bm25` (sparse) |
| Reranking | `sentence-transformers` (`CrossEncoder` on CPU) |
| Tooling & Telemetry | SQLite (`it_ops.db`), FastMCP (`mcp_server.py` / `mcp_client.py`) |
| Backend API | FastAPI, Pydantic, Uvicorn |
| Frontend UI | Streamlit (`frontend/ui.py`) |

## Project Structure

```text
autonomous-it-ops-resolver/
├── api/
│   └── app.py                  # FastAPI endpoints (/health, /tickets/resolve, /tickets/{thread_id}/approve)
├── data/
│   ├── runbooks/               # Markdown IT-Ops SOPs indexed into Qdrant
│   ├── it_ops.db               # SQLite operational database (servers, users, tickets)
│   └── checkpoints.db          # LangGraph SqliteSaver checkpoint store
├── frontend/
│   └── ui.py                   # Streamlit UI with health status and binary Approve/Reject HITL controls
├── scripts/
│   ├── seed_db.py              # Seeds data/it_ops.db with sample infrastructure and ticket records
│   └── index_runbooks.py       # Creates Qdrant hybrid collection and indexes data/runbooks/*.md
├── src/
│   ├── agents/
│   │   ├── runbook_agent.py    # Hybrid retrieval + reranking node
│   │   ├── sql_agent.py        # Read-only SQL + MCP diagnostic node
│   │   └── ops_agent.py        # Structured remediation proposer node
│   ├── tools/
│   │   ├── sql_tools.py        # Read-only SQLite query tools
│   │   └── ops_tools.py        # Action execution tools (restart_server, reset_user_password, update_ticket_status)
│   ├── config.py               # Environment and model configuration
│   ├── graph.py                # LangGraph DAG, intake gate, HITL interrupt, and execution node
│   ├── guardrails.py           # Prompt-injection detection and XML escaping
│   ├── main.py                 # CLI runner for testing tickets and HITL resume locally
│   ├── mcp_client.py           # FastMCP client wrapper
│   ├── mcp_server.py           # FastMCP telemetry server
│   ├── retriver.py             # Qdrant hybrid search + CrossEncoder reranker
│   ├── schemas.py              # Pydantic models (API requests/responses, structured LLM outputs)
│   └── state.py                # LangGraph AgentState TypedDict
├── graph_architecture.png      # Exported LangGraph topology diagram
├── test_tickets.json           # End-to-end test payloads covering all 4 graph branches
├── requirements.txt
└── .env.example
```

## Local Setup & Run Commands

### 1. Prerequisites
- Python 3.11+
- [Qdrant](https://qdrant.tech/) running locally (default: `http://localhost:6333`)
- [Ollama](https://ollama.com/) running locally with your configured embedding model pulled
- A Groq API key

### 2. Install Dependencies & Configure Environment
```bash
git clone <your-repo-url>
cd autonomous-it-ops-resolver
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```
Fill in `GROQ_API_KEY`, `QDRANT_URL`, `OLLAMA_BASE_URL`, and model names inside `.env`.

### 3. Seed Database & Index Runbooks
```bash
python -m scripts.seed_db
python -m scripts.index_runbooks
```

### 4. Run the Full Stack (FastAPI + Streamlit)
Start the FastAPI backend in Terminal 1:
```bash
uvicorn api.app:app --reload
```
Start the Streamlit UI in Terminal 2:
```bash
streamlit run frontend/ui.py
```
- Swagger API Docs: `http://127.0.0.1:8000/docs`
- Streamlit UI: `http://localhost:8501`

*(Optional)* Run the CLI workflow directly without FastAPI/Streamlit:
```bash
python -m src.main
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Verifies Qdrant connectivity and returns indexed point count for the runbooks collection. |
| `POST` | `/tickets/resolve` | Submits `ticket_id` and `ticket_text`. Returns either `completed` with `final_resolution`, or `awaiting_approval` with `thread_id` and proposed action payload. |
| `POST` | `/tickets/{thread_id}/approve` | Resumes a paused LangGraph thread via `Command(resume=decision)` (`"approved"` or `"rejected"`) and returns the final execution result. |

## End-to-End Testing

Sample payloads and expected outcomes are provided in `test_tickets.json` covering all four execution paths:

1. **Production Incident (HITL -> Approve):** Pauses with `awaiting_approval`, executes server restart after operator approval.
2. **Production Incident (HITL -> Reject):** Pauses with `awaiting_approval`, aborts mutation and logs rejection.
3. **Staging / Low-Risk Incident:** Auto-resolves without triggering an interrupt.
4. **Out-of-Scope / Off-Topic Ticket:** Blocked immediately at `intake_gate` with zero tool calls.