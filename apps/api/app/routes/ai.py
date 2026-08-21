from fastapi import APIRouter, HTTPException, Body
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from ..ai.interpreter import ask_astrova, interpret_specific

router = APIRouter(tags=["ai"])

class AskRequest(BaseModel):
    structured_chart: Dict[str, Any] = Field(..., description="The full JSON chart emitted by the engine.")
    message: str = Field(..., description="The user's question.")
    history: Optional[List[Dict[str, str]]] = Field(default=None, description="Previous messages in chat.")

class InterpretRequest(BaseModel):
    structured_chart: Dict[str, Any] = Field(..., description="The full JSON chart emitted by the engine.")
    topic: str = Field(..., description="The specific topic to interpret (e.g., '10th house').")

@router.post("/ask")
async def ask_ai(req: AskRequest):
    """
    Query the AI Astrologer.
    Expects the structured chart context and the user message.
    """
    try:
        response = await ask_astrova(req.structured_chart, req.message, req.history)
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/interpret")
async def interpret_ai(req: InterpretRequest):
    """
    Get a focused interpretation on a specific topic.
    """
    try:
        response = await interpret_specific(req.structured_chart, req.topic)
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
