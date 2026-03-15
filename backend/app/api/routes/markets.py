"""EdgeFlow AI — Prediction Markets Routes"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.modules.prediction.analyzer import PredictionMarketAnalyzer

router = APIRouter()

class MarketSearchRequest(BaseModel):
    prompt: str
    category: Optional[str] = None
    min_edge: float = 0.05
    platform: Optional[str] = None

@router.post("/opportunities")
async def find_opportunities(request: MarketSearchRequest):
    try:
        analyzer = PredictionMarketAnalyzer()
        return await analyzer.find_opportunities(request.prompt, {
            "category": request.category,
            "min_edge": request.min_edge,
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/positions")
async def build_positions(request: MarketSearchRequest):
    try:
        analyzer = PredictionMarketAnalyzer()
        return await analyzer.build_positions(request.prompt, {
            "category": request.category,
            "min_edge": request.min_edge,
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
