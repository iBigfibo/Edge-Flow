"""
EdgeFlow AI — Chat API Route
The primary endpoint: natural language → workflow result + AI reply.
"""

from fastapi import APIRouter, HTTPException
from app.schemas.models import ChatRequest, ChatResponse
from app.core.workflow_engine import workflow_engine

router = APIRouter()


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint.
    Send a natural language message and receive a structured + conversational response.

    Example messages:
    - "Research today's best teams to score"
    - "Build a low-risk ticket for today's Premier League games"
    - "Find mispriced prediction markets today"
    - "Convert this ticket from Pinnacle to Bet365 format"
    - "Make this ticket safer"
    """
    try:
        response = await workflow_engine.process(request)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/suggestions")
async def get_suggestions():
    """Return example prompts to help users get started."""
    return {
        "sports": [
            "Research today's best teams to score",
            "Check today's Champions League matches and give statistically backed picks",
            "Find the best over 2.5 goals opportunities today",
            "Play all the favorite teams from today's games",
            "Build a low-risk accumulator for today",
        ],
        "prediction_markets": [
            "Find prediction markets today where the probability seems mispriced",
            "Analyze political markets where the AI probability differs from market probability",
            "Take positions where AI probability is at least 15% higher than market probability",
            "Find safer prediction markets with similar exposure",
        ],
        "ticket_management": [
            "Convert this ticket from Pinnacle format to Bet365 format",
            "Make this ticket safer",
            "Convert this ticket from over 2.5 goals to over 0.5 goals",
            "Show the risk breakdown for my current ticket",
        ],
    }
