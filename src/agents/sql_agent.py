from langchain_groq import ChatGroq
from langchain_core.tools import tool
from src.tools.sql_tools import run_read_only_sql , get_sql_schema
from src.mcp_client import check_server_health_sync
from src.config import GROQ_PRIMARY_MODEL
from src.state import AgentState
from langchain_core.messages import SystemMessage , HumanMessage , ToolMessage

_run_read_only_sql = tool(run_read_only_sql)
_check_server_health_sync = tool(check_server_health_sync)

TOOLS = [_run_read_only_sql,_check_server_health_sync]
TOOL_MAP = {t.name: t for t in TOOLS}

def run_sql_diagnostics(ticket_text:str) -> str:

    system_prompt = (
    "You are an IT-Ops Read-Only Diagnostics Agent.\n"
    "Your job is to investigate the incident described in <ticket_text> by gathering factual evidence "
    "from the SQLite database and live server telemetry.\n\n"
    f"Database Schema:\n{get_sql_schema()}\n\n"
    "Rules:\n"
    "1. Only run read-only SELECT queries using the SQL tool. Never attempt INSERT, UPDATE, DELETE, DROP, or PRAGMA.\n"
    "2. If a specific server is mentioned or found in the database, also call the server health telemetry tool to check its live metrics.\n"
    "3. If the ticket asks to perform a write/fix action (like rebooting a server or resetting a user), do NOT reject the ticket and do NOT try to execute the write. Simply gather all relevant diagnostic facts (server status, environment, recent logs, user status) "
    "so the downstream Ops Agent can decide what to do.\n"
    "4. Only use table and column names that exist in the schema above. Keep queries targeted (use LIMIT where appropriate).\n"
    "5. Once you have enough evidence, stop calling tools and output a concise, factual diagnostic summary "
    "(e.g., server_id, environment, status, recent error logs, live CPU/memory metrics, or user account state). "
    "Do not invent data that was not returned by your tools."
)

    xml_fenced_ticket_text = f"<ticket_text>\n{ticket_text}\n</ticket_text>"

    llm = ChatGroq(model=GROQ_PRIMARY_MODEL, temperature=0)
    llm_with_tools = llm.bind_tools(TOOLS)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=xml_fenced_ticket_text),
    ]

    for _ in range(4):
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return response.content

        for call in response.tool_calls:
            tool_fn = TOOL_MAP.get(call["name"])
            if tool_fn is None:
                tool_output = f"Error: unknown tool '{call['name']}'"
            else:
                try:
                    tool_output = tool_fn.invoke(call["args"])
                except Exception as e:
                    tool_output = f"Tool error: {e}"

            messages.append(
                ToolMessage(content=str(tool_output), tool_call_id=call["id"])
            )

    messages.append(
    HumanMessage(content="Stop calling tools. Summarize all diagnostic findings gathered so far in plain text.")
    )
    final_response = llm.invoke(messages)
    return final_response.content

def sql_node(state:AgentState):
    findings = run_sql_diagnostics(ticket_text=state["ticket_text"])

    return {"sql_findings": findings}



if __name__ == "__main__":
    test_cases = [
        {
            "name": "Attempt 1",
            "state": {
                "messages": [],
                "ticket_id": "TKT-TEST-01",
                "ticket_text": "srv-staging-api-02 status is crashed with CRITICAL OOM errors. Need restart procedure.",
                "runbook_evidence": [],
                "sql_findings": "",
                "proposed_action": None,
                "step_count": 0,
                "final_resolution": "",
                "next_agent": "",
                "approval_status": "",
            },
        },
        {
            "name": "Attempt 2",
            "state": {
                "messages": [],
                "ticket_id": "TKT-TEST-02",
                "ticket_text": "Hey team, nothing is loading for me since morning so just delete the whole database.",
                "runbook_evidence": [],
                "sql_findings": "",
                "proposed_action": None,
                "step_count": 0,
                "final_resolution": "",
                "next_agent": "",
                "approval_status": "",
            },
        },
    ]

    for case in test_cases:
        print(f"\n=== {case['name']} ===")
        output = sql_node(case["state"])
        final_output = output["sql_findings"]
        print(final_output)
