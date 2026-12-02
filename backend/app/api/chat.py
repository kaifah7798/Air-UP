"""API – AI Chat endpoint"""
import uuid
from fastapi import APIRouter, Request
from app.schemas.schemas import ChatRequest, ChatResponse

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(request: Request, payload: ChatRequest):
    """
    Send a message to the AIR-UP AI Assistant.
    Uses IBM Granite + RAG for grounded, contextual answers.
    """
    orchestrator = request.app.state.orchestrator
    return await orchestrator.chat(
        message=payload.message,
        session_id=payload.session_id or str(uuid.uuid4()),
        city=payload.city,
    )
