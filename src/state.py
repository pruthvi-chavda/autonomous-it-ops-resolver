from typing import TypedDict,Annotated
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    messages:Annotated[list[AnyMessage],add_messages]
    ticket_id:str
    ticket_text:str
    runbook_evidence:list[str]
    sql_findings:str
    proposed_action: dict | None
    step_count:int
    final_resolution:str
    next_agent:str
    approval_status:str