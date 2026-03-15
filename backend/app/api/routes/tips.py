"""EdgeFlow AI — Tips Routes"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.modules.tips.engine import TipsEngine

router = APIRouter()

class TipsRequest(BaseModel):
    competition: Optional[str] = "Premier League"
    include_markets: bool = True

class QuickTipRequest(BaseModel):
    prompt: str
    competition: Optional[str] = None

@router.get("/daily")
async def get_daily_tips(competition: str = "Premier League"):
    """Get today's full tips package."""
    try:
        engine = TipsEngine()
        return await engine.generate_daily_tips({"competition": competition})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/quick")
async def get_quick_tip(request: QuickTipRequest):
    """Generate a quick tip for a specific request."""
    try:
        engine = TipsEngine()
        return await engine.generate_quick_tip(request.prompt, {"competition": request.competition})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
