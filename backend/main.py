from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional

from backend.agent import get_gemini_response, init_rag
from backend.database import get_all_leads, get_conversations_for_lead, update_lead_status
from backend.scheduler import scheduler, followup_queue, approve_and_send_followup, reject_followup

app = FastAPI()

# Initialize RAG on startup and start scheduler
@app.on_event("startup")
async def startup_event():
    init_rag()
    if not scheduler.running:
        scheduler.start()
        print("Scheduler started...")

@app.on_event("shutdown")
async def shutdown_event():
    if scheduler.running:
        scheduler.shutdown()
        print("Scheduler shut down.")

class ChatRequest(BaseModel):
    user_message: str
    lead_id: Optional[int] = None

@app.post("/chat")
async def chat_endpoint(request: ChatRequest):
    response, intent, name, phone, product_interest, lead_id = get_gemini_response(request.user_message, request.lead_id)
    return {
        "agent_response": response,
        "intent": intent,
        "lead_info": {
            "name": name,
            "phone": phone,
            "product_interest": product_interest,
            "lead_id": lead_id
        }
    }

@app.get("/leads")
async def get_leads():
    leads = get_all_leads()
    return {"leads": leads}

@app.get("/leads/{lead_id}/conversations")
async def get_lead_conversations(lead_id: int):
    conversations = get_conversations_for_lead(lead_id)
    return {"conversations": conversations}

@app.put("/leads/{lead_id}/status")
async def update_lead_status_endpoint(lead_id: int, status: str):
    update_lead_status(lead_id, status)
    return {"message": f"Lead {lead_id} status updated to {status}"}

@app.get("/followup_queue")
async def get_followup_queue_endpoint():
    return {"followup_queue": followup_queue}

@app.post("/followup_queue/{lead_id}/approve")
async def approve_followup_endpoint(lead_id: int):
    if approve_and_send_followup(lead_id):
        return {"message": f"Follow-up for lead {lead_id} approved and sent."}
    return {"message": f"Follow-up for lead {lead_id} not found in queue."}, 404

@app.post("/followup_queue/{lead_id}/reject")
async def reject_followup_endpoint(lead_id: int):
    if reject_followup(lead_id):
        return {"message": f"Follow-up for lead {lead_id} rejected."}
    return {"message": f"Follow-up for lead {lead_id} not found in queue."}, 404
