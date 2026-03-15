"""EdgeFlow AI — Arbitrage Routes"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.modules.arb.engine import SportsArbEngine, PredictionMarketArbEngine

router = APIRouter()

class ArbScanRequest(BaseModel):
    sport: str = "soccer_epl"
    min_profit_pct: float = 0.5
    min_value_edge: float = 0.05

@router.post("/sports")
async def scan_sports_arb(request: ArbScanRequest):
    """Scan for true arbitrage and value bets across bookmakers."""
    try:
        engine = SportsArbEngine()
        return await engine.scan(request.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/markets")
async def scan_market_arb():
    """Scan for cross-platform prediction market arbitrage."""
    try:
        engine = PredictionMarketArbEngine()
        return await engine.scan({})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sports/quick")
async def quick_sports_arb(sport: str = "soccer_epl"):
    """Quick scan with default params."""
    try:
        engine = SportsArbEngine()
        return await engine.scan({"sport": sport})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
