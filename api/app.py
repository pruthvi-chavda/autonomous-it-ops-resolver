from fastapi import FastAPI,HTTPException
from src.schemas import TicketRequest,ApproveTicket,HealthResponse
import uuid
from src.graph import graph
from langgraph.types import Command
from scripts.index_runbooks import get_qdrant_client
from src.config import QDRANT_COLLECTION
app = FastAPI(title="Autonomous IT Ops Resolver")

@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Verify Qdrant connectivity and report total indexed vector points."""
    try:
        client = get_qdrant_client()
        if client.collection_exists(QDRANT_COLLECTION):
            point_count = client.count(collection_name=QDRANT_COLLECTION).count
        else:
            point_count = 0

        return HealthResponse(
            status="ok",
            qdrant_connected=True,
            collection_name=QDRANT_COLLECTION,
            indexed_points=point_count,
        )
    except Exception:
        return HealthResponse(
            status="degraded",
            qdrant_connected=False,
            collection_name=QDRANT_COLLECTION,
            indexed_points=0,
        )

@app.post("/tickets/resolve")
def resolve_ticket(request:TicketRequest):

    ticket_id = request.ticket_id.strip()
    ticket_text = request.ticket_text.strip()

    if not ticket_id or not ticket_text:
        raise HTTPException(
            status_code=400,
            detail="ticket_id and ticket_text cannot be empty.",
        )
    
    thread_id = f"{ticket_id}-{uuid.uuid4().hex[:6]}"

    config = {"configurable":{"thread_id":thread_id}}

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

    try:
        result = graph.invoke(initial_state,config=config)

        if "__interrupt__" in result:

            return {"status":"awaiting_approval",
                    "thread_id": thread_id,
                    "payload": result["__interrupt__"][0].value}

        return {
            "status": "completed",
            "ticket_id": ticket_id,
            "thread_id": thread_id,
            "approval_status": result.get("approval_status"),
            "final_resolution": result.get("final_resolution", ""),
             }
        

    except HTTPException:
        raise 
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")

@app.post("/tickets/{thread_id}/approve")
def approve_ticket(thread_id:str,request:ApproveTicket):
    decision = request.decision
    config = {"configurable": {"thread_id": thread_id}}

    try:
        result = graph.invoke(Command(resume=decision),config=config)
        return {
            "status": "completed",
            "thread_id": thread_id,
            "ticket_id": result.get("ticket_id"),
            "approval_status": result.get("approval_status"),
            "final_resolution": result.get("final_resolution", ""),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resume thread: {str(e)}")

    
