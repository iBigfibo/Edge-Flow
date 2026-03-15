"""EdgeFlow AI — Risk Adjustment Routes"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.schemas.models import RiskLevel
from app.modules.risk.adjuster import RiskAdjustmentEngine

router = APIRouter()

class AdjustRequest(BaseModel):
    ticket: dict
    target_risk: RiskLevel = RiskLevel.LOW
    preserve_events: bool = True

@router.post("/adjust")
async def adjust_risk(request: AdjustRequest):
    try:
        engine = RiskAdjustmentEngine()
        return engine.adjust(request.ticket, request.target_risk, request.preserve_events)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
