"""EdgeFlow AI — Research Routes"""
from fastapi import APIRouter, HTTPException
from app.schemas.models import ResearchRequest
from app.modules.sports.research import SportsResearchEngine

router = APIRouter()

@router.post("/sports")
async def research_sports(request: ResearchRequest):
    try:
        engine = SportsResearchEngine()
        return await engine.research(request.prompt, {
            "date": request.date,
            "competition": request.competition,
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sports/today")
async def today_fixtures(competition: str = None):
    from datetime import date
    engine = SportsResearchEngine()
    return await engine.research("Today's fixtures", {
        "date": str(date.today()),
        "competition": competition,
    })
