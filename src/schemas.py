from pydantic import BaseModel
from typing import Literal

class SupervisorDecision(BaseModel):
        next_agent:Literal['runbook_agent','sql_agent','ops_agent','FINISH']
        reasoning: str

class ChunkGrade(BaseModel):
        is_relevant : bool
        reason: str
        rewritten_query: str | None    

class ProposedAction(BaseModel):
        action_type: Literal["restart_server", "reset_user_password", "escalate", "none"]
        target_resource:str
        ticket_id:str
        risk_level:Literal["low", "high"]
        requires_hitl: bool
        reason: str

class InitialDecision(BaseModel):
    is_it_ops: bool
    rejection_message: str | None


class TicketRequest(BaseModel):
   ticket_id :str
   ticket_text : str

class ApproveTicket(BaseModel):
    decision: Literal["approved", "rejected"]

class HealthResponse(BaseModel):
    status: str
    qdrant_connected: bool
    collection_name: str
    indexed_points: int