import uuid
from langgraph.types import Command
from src.graph import graph


def main() -> None:
    print("=== Autonomous IT-Ops Incident Resolver ===")
    ticket_id = input("Ticket ID (e.g., INC-1001): ").strip() or "INC-1001"
    ticket_text = input("Describe the incident: ").strip()

    if not ticket_text:
        print("Empty ticket text. Exiting.")
        return

    thread_id = f"{ticket_id}-{uuid.uuid4().hex[:6]}"
    config = {"configurable": {"thread_id": thread_id}}

    initial_state = {
        "messages": [],
        "ticket_id": ticket_id,
        "ticket_text": ticket_text,
        "runbook_evidence": [],
        "sql_findings": "",
        "proposed_action": None,
        "step_count": 0,
        "final_resolution": "",
        "next_agent": "",
        "approval_status": "",
    }

    result = graph.invoke(initial_state, config=config)

    if "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        action = payload["proposed_action"]
        print("\n--- HUMAN APPROVAL REQUIRED ---")
        print(f"Ticket: {payload['ticket_id']}")
        print(f"Action: {action['action_type']} -> {action['target_resource']}")
        print(f"Risk:   {action['risk_level']}")
        print(f"Reason: {action['reason']}")

        while True:
            decision = input("\nApprove action? (approved / rejected): ").strip().lower()
            if decision in ("approved", "rejected"):
                break
            print("Type 'approved' or 'rejected'.")

        result = graph.invoke(Command(resume=decision), config=config)

    print("\n--- RESULT ---")
    print("Status:    ", result.get("approval_status"))
    print("Resolution:", result.get("final_resolution"))


if __name__ == "__main__":
    main()