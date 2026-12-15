from src.state import AgentState
from src.retriever import retrieve_documents
from langchain_core.documents import Document
from langchain_groq import ChatGroq
from src.config import GROQ_FALLBACK_MODEL
from langchain_core.messages import SystemMessage , AIMessage, HumanMessage
from src.schemas import ChunkGrade

def retrieve_runbooks(query:str) -> list[str]:
    docs = retrieve_documents(query=query)

    return ([d.page_content for d in docs])

def grade_and_rewrite(ticket_text: str, docs: list[str]) -> ChunkGrade:
    system_prompt = (
        "You are an IT-Ops runbook grader.\n"
        "Compare <ticket_text> against <retrieved_docs>.\n"
        "- Set is_relevant = True if the retrieved docs contain actionable SOP steps "
        "that directly address the ticket's issue(s); otherwise False.\n"
        "- Provide a brief reason explaining your decision.\n"
        "- If is_relevant is False, write a concise rewritten_query focused on "
        "technical symptoms, service names, or error codes (strip conversational fluff).\n"
        "- If is_relevant is True, set rewritten_query to None."
    )

    formatted_docs = "\n\n---\n\n".join(docs) if docs else "No documents retrieved."
    human_content = (
        f"<ticket_text>\n{ticket_text}\n</ticket_text>\n\n"
        f"<retrieved_docs>\n{formatted_docs}\n</retrieved_docs>"
    )

    prompt = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_content),
    ]

    llm = ChatGroq(model=GROQ_FALLBACK_MODEL, temperature=0)
    structured_llm = llm.with_structured_output(ChunkGrade)
    return structured_llm.invoke(prompt)


def runbook_node(state:AgentState)-> dict:
    
    docs = retrieve_runbooks(state["ticket_text"])
    for i in range(2):
        result = grade_and_rewrite(state["ticket_text"],docs)

        if result.is_relevant :
            return {"runbook_evidence":docs}

        rewrite_query = result.rewritten_query

        docs = retrieve_runbooks(rewrite_query)
    return {"runbook_evidence": docs}

def runbook_node(state: AgentState) -> dict:
    query = state["ticket_text"]
    docs: list[str] = []
    
    for attempt in range(2):
        
        docs = retrieve_runbooks(query)
        result = grade_and_rewrite(state["ticket_text"], docs)

        if result.is_relevant:
            return {"runbook_evidence": docs}

        if attempt == 0 and result.rewritten_query and result.rewritten_query.strip():
            query = result.rewritten_query.strip()
        else:
            break
    return {"runbook_evidence": docs}

if __name__ == "__main__":
    test_cases = [
        {
            "name": "should pass on Attempt 1",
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
            "name": "should trigger rewrite on Attempt 1",
            "state": {
                "messages": [],
                "ticket_id": "TKT-TEST-02",
                "ticket_text": "Hey team, nothing is loading for me since morning and the portal just kicks me out every time I try to get in.",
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
        output = runbook_node(case["state"])
        docs = output["runbook_evidence"]
        print(f"Returned {len(docs)} SOP(s)")
        for i, doc in enumerate(docs, start=1):
            print(f"[{i}] {doc[:180].replace(chr(10), ' ')}...")