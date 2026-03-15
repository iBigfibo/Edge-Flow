"""EdgeFlow AI — Ticket Routes"""
from fastapi import APIRouter, HTTPException
from app.schemas.models import TicketBuildRequest
from app.modules.ticket.builder import TicketBuilder

router = APIRouter()

@router.post("/build")
async def build_ticket(request: TicketBuildRequest):
    try:
        builder = TicketBuilder()
        return await builder.build_from_prompt(request.prompt, request.platform, {
            "stake": request.stake,
            "risk_level": request.risk_preference.value,
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
