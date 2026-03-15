"""EdgeFlow AI — Converter Routes"""
from fastapi import APIRouter, HTTPException
from typing import Optional
from pydantic import BaseModel
from app.schemas.models import Platform, OddsFormat
from app.modules.converter.converter import PlatformConverter

router = APIRouter()

class ConvertRequest(BaseModel):
    ticket: dict
    target_platform: Platform
    target_odds_format: OddsFormat = OddsFormat.DECIMAL

@router.post("/ticket")
async def convert_ticket(request: ConvertRequest):
    try:
        converter = PlatformConverter()
        return converter.convert_ticket(request.ticket, request.target_platform, request.target_odds_format)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
