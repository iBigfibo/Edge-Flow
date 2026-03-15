"""
EdgeFlow AI — Pydantic Schemas
All request/response models for the API.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict, Literal
from enum import Enum
from datetime import datetime


# ── Enums ────────────────────────────────────────────────────────────────────

class Platform(str, Enum):
    BET365 = "bet365"
    PINNACLE = "pinnacle"
    DRAFTKINGS = "draftkings"
    FANDUEL = "fanduel"
    STAKE = "stake"
    ONEXBET = "1xbet"
    POLYMARKET = "polymarket"
    KALSHI = "kalshi"
    AUGUR = "augur"
    GNOSIS = "gnosis"


class MarketType(str, Enum):
    HOME_WIN = "1"
    DRAW = "X"
    AWAY_WIN = "2"
    OVER_0_5 = "over_0.5"
    OVER_1_5 = "over_1.5"
    OVER_2_5 = "over_2.5"
    OVER_3_5 = "over_3.5"
    UNDER_2_5 = "under_2.5"
    BTTS_YES = "btts_yes"
    BTTS_NO = "btts_no"
    DOUBLE_CHANCE_1X = "dc_1x"
    DOUBLE_CHANCE_X2 = "dc_x2"
    DOUBLE_CHANCE_12 = "dc_12"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class OddsFormat(str, Enum):
    DECIMAL = "decimal"
    FRACTIONAL = "fractional"
    AMERICAN = "american"


# ── Chat ─────────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []
    platform: Optional[Platform] = None
    context: Optional[Dict[str, Any]] = {}


class ChatResponse(BaseModel):
    reply: str
    workflow_result: Optional[Any] = None
    workflow_type: Optional[str] = None
    suggestions: List[str] = []


# ── Sports / Events ───────────────────────────────────────────────────────────

class Team(BaseModel):
    id: Optional[str] = None
    name: str
    form: Optional[str] = None          # e.g. "WWDLW"
    goals_scored_avg: Optional[float] = None
    goals_conceded_avg: Optional[float] = None
    win_rate: Optional[float] = None


class Fixture(BaseModel):
    id: str
    home_team: Team
    away_team: Team
    competition: str
    kickoff: datetime
    venue: Optional[str] = None
    status: str = "scheduled"


class HeadToHead(BaseModel):
    home_wins: int
    draws: int
    away_wins: int
    total_games: int
    avg_goals: float
    last_5: List[str]   # e.g. ["H", "D", "A", "H", "H"]


class ResearchResult(BaseModel):
    fixture: Fixture
    home_win_probability: float     # AI-estimated
    draw_probability: float
    away_win_probability: float
    market_odds: Optional[Dict[str, float]] = None
    implied_probabilities: Optional[Dict[str, float]] = None
    edge: Optional[Dict[str, float]] = None   # Our prob - implied prob
    h2h: Optional[HeadToHead] = None
    over_2_5_probability: float = 0.0
    btts_probability: float = 0.0
    confidence: float = 0.0
    recommendation: Optional[str] = None
    analysis: Optional[str] = None


# ── Ticket / Selections ───────────────────────────────────────────────────────

class Selection(BaseModel):
    event: str
    home_team: str
    away_team: str
    market: str
    market_type: Optional[MarketType] = None
    odds: float
    probability: Optional[float] = None
    risk_level: Optional[RiskLevel] = RiskLevel.MEDIUM
    fixture_id: Optional[str] = None


class Ticket(BaseModel):
    id: Optional[str] = None
    platform: Platform
    selections: List[Selection]
    total_odds: Optional[float] = None
    stake: Optional[float] = None
    potential_return: Optional[float] = None
    risk_score: Optional[float] = None
    risk_level: Optional[RiskLevel] = None
    booking_code: Optional[str] = None
    created_at: Optional[datetime] = None


class TicketBuildRequest(BaseModel):
    prompt: str
    platform: Platform = Platform.BET365
    stake: Optional[float] = 10.0
    max_odds: Optional[float] = 10.0
    risk_preference: RiskLevel = RiskLevel.MEDIUM


# ── Prediction Markets ────────────────────────────────────────────────────────

class PredictionMarket(BaseModel):
    id: str
    platform: Platform
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    market_yes_probability: float     # Current market-implied YES probability
    market_no_probability: float
    ai_yes_probability: Optional[float] = None
    ai_no_probability: Optional[float] = None
    edge: Optional[float] = None      # AI prob - market prob
    volume: Optional[float] = None    # Trading volume
    liquidity: Optional[float] = None
    end_date: Optional[datetime] = None
    url: Optional[str] = None


class PredictionPosition(BaseModel):
    market_id: str
    market_title: str
    platform: Platform
    side: Literal["YES", "NO"]
    market_probability: float
    ai_probability: float
    edge: float
    liquidity: Optional[float] = None
    suggested_stake: Optional[float] = None
    confidence: float
    reasoning: Optional[str] = None


# ── Converter ─────────────────────────────────────────────────────────────────

class ConvertTicketRequest(BaseModel):
    ticket: Ticket
    target_platform: Platform
    target_odds_format: OddsFormat = OddsFormat.DECIMAL


class ConvertPredictionRequest(BaseModel):
    positions: List[PredictionPosition]
    source_platform: Platform
    target_platform: Platform


# ── Risk ──────────────────────────────────────────────────────────────────────

class RiskAdjustRequest(BaseModel):
    ticket: Ticket
    target_risk: RiskLevel = RiskLevel.LOW
    preserve_events: bool = True   # Keep same matches, just change markets


class RiskAdjustResult(BaseModel):
    original_ticket: Ticket
    adjusted_ticket: Ticket
    changes: List[Dict[str, str]]
    risk_reduction: float


# ── OCR ───────────────────────────────────────────────────────────────────────

class OCRResult(BaseModel):
    raw_text: str
    extracted_ticket: Optional[Ticket] = None
    extracted_markets: List[Selection] = []
    platform_detected: Optional[Platform] = None
    confidence: float


# ── Research Request ──────────────────────────────────────────────────────────

class ResearchRequest(BaseModel):
    prompt: str
    competition: Optional[str] = None
    date: Optional[str] = None        # YYYY-MM-DD, defaults to today
    platform: Optional[Platform] = None
