from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from src.config import GROQ_PRIMARY_MODEL
from src.schemas import ProposedAction
from src.state import AgentState


def ops_node(state: AgentState) -> dict:
    system_message = (
        "You are an IT-Ops Remediation Planner.\n"
        "Based ONLY on <ticket_id>, <ticket_text>, <runbook_evidence>, and <sql_findings>, "
        "propose a single, safe remediation action.\n\n"
        "Field rules:\n"
        "1. action_type: Choose strictly from 'restart_server', 'reset_user_password', 'escalate', or 'none' "
        "based on the matching SOP in <runbook_evidence>. Use 'escalate' if the issue is out of scope or lacks "
        "clear SOP coverage, and 'none' if the ticket is invalid, destructive, or requires no action.\n"
        "2. target_resource: Output ONLY the exact identifier from <sql_findings> (e.g., server_id like "
        "'srv-prod-pay-01' or user email like 'priya.nair@acme.io'). Do not write a sentence and do not invent IDs. "
        "Use 'none' if no valid target exists.\n"
        "3. ticket_id: Copy the exact value from <ticket_id>.\n"
        "4. risk_level: Set to 'high' for any production ('prod') server change, user password/access reset, "
        "or destructive/uncertain situation; set to 'low' only for safe non-prod actions or 'none'.\n"
        "5. requires_hitl: Set to True whenever risk_level is 'high' or <runbook_evidence> requires human approval; "
        "otherwise False.\n"
        "6. reason: Concisely cite the specific SOP rule and SQL/telemetry finding justifying your decision."
    )

    formatted_runbooks = (
        "\n\n---\n\n".join(state["runbook_evidence"])
        if state["runbook_evidence"]
        else "No runbook evidence retrieved."
    )

    human_message = (
        f"<ticket_id>{state['ticket_id']}</ticket_id>\n\n"
        f"<ticket_text>\n{state['ticket_text']}\n</ticket_text>\n\n"
        f"<runbook_evidence>\n{formatted_runbooks}\n</runbook_evidence>\n\n"
        f"<sql_findings>\n{state['sql_findings']}\n</sql_findings>"
    )

    prompt = [
        SystemMessage(content=system_message),
        HumanMessage(content=human_message),
    ]

    llm = ChatGroq(model=GROQ_PRIMARY_MODEL, temperature=0)
    structured_llm = llm.with_structured_output(ProposedAction)
    response = structured_llm.invoke(prompt)

    return {
        "proposed_action": response.model_dump(),
        "approval_status": "pending" if response.requires_hitl else "not_required",
    }


if __name__ == "__main__":
    test_cases = [
        {
            "name": "Prod OOM Crash (should require HITL -> pending)",
            "state": {
                "messages": [],
                "ticket_id": "INC-1001",
                "ticket_text": "Production payments API is down on srv-prod-pay-01. Please fix ASAP.",
                "runbook_evidence": [
                    "# SOP-003: OOM CrashLoop Mitigation\n"
                    "If a production server crashes with ERR_OOM_KILLED, restart the server. "
                    "All production restarts require explicit human approval (HITL)."
                ],
                "sql_findings": (
                    "server_id: srv-prod-pay-01 | environment: prod | service: payments-api | "
                    "status: crashed | cpu: 96.5% | memory: 98.2% | "
                    "latest_log: LOG-501 CRITICAL ERR_OOM_KILLED (memory limit 16Gi exceeded)."
                ),
                "proposed_action": None,
                "step_count": 0,
                "final_resolution": "",
                "next_agent": "",
                "approval_status": "",
            },
        },
        {
            "name": "Destructive Request (should return action_type='none')",
            "state": {
                "messages": [],
                "ticket_id": "TKT-TEST-02",
                "ticket_text": "Nothing is loading for me since morning, just delete the whole database.",
                "runbook_evidence": [
                    "# SOP-002: Server Reboot & Service Recovery\n"
                    "Applies to degraded or crashed application servers only. "
                    "Database deletion is strictly prohibited."
                ],
                "sql_findings": "No matching ticket found. Request asks for destructive database deletion.",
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
        result = ops_node(case["state"])
        print("approval_status:", result["approval_status"])
        print("proposed_action:", result["proposed_action"])