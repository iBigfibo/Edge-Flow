"""
EdgeFlow AI — Ticket Builder
Constructs structured betting tickets from research results.
Supports all major sportsbook formats.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.schemas.models import Platform, RiskLevel, Selection, Ticket
from app.modules.sports.research import SportsResearchEngine


# ── Platform-specific market label maps ───────────────────────────────────────

PLATFORM_LABELS = {
    Platform.BET365:    {"1": "1", "X": "X", "2": "2", "over_2.5": "Over 2.5 Goals", "btts_yes": "Both Teams To Score"},
    Platform.PINNACLE:  {"1": "Home", "X": "Draw", "2": "Away", "over_2.5": "Over 2.5", "btts_yes": "BTTS Yes"},
    Platform.DRAFTKINGS:{"1": "Home ML", "X": "Draw", "2": "Away ML", "over_2.5": "Total Over 2.5", "btts_yes": "Both Teams Score"},
    Platform.FANDUEL:   {"1": "Home Moneyline", "X": "Draw", "2": "Away Moneyline", "over_2.5": "Over 2.5", "btts_yes": "Both Teams to Score"},
    Platform.STAKE:     {"1": "1", "X": "X", "2": "2", "over_2.5": "Over 2.5 Goals", "btts_yes": "GG"},
    Platform.ONEXBET:   {"1": "W1", "X": "X", "2": "W2", "over_2.5": "Total Over(2.5)", "btts_yes": "Both to Score - Yes"},
}


class TicketBuilder:
    """
    Builds a betting ticket based on natural language instruction.
    Filters by risk preference, formats for the target platform.
    """

    def __init__(self):
        self.research_engine = SportsResearchEngine()

    async def build_from_prompt(
        self,
        prompt: str,
        platform: Platform,
        params: Dict[str, Any],
    ) -> Dict:
        """
        Main entry: interpret prompt → fetch research → build ticket.
        """
        # Run research
        research_data = await self.research_engine.research(prompt, params)
        results = research_data.get("results", [])

        if not results:
            return {"ticket": None, "message": "No fixtures found for the requested criteria."}

        # Determine intent from prompt keywords
        intent = self._parse_ticket_intent(prompt.lower())
        risk_level = RiskLevel(params.get("risk_level", "medium"))
        stake = float(params.get("stake", 10.0))

        # Select picks based on intent
        selections = self._select_picks(results, intent, risk_level, platform)

        if not selections:
            return {"ticket": None, "message": "No selections matched your criteria."}

        # Calculate ticket totals
        total_odds = 1.0
        for sel in selections:
            total_odds *= sel["odds"]

        ticket_id = str(uuid.uuid4())[:8].upper()

        ticket = {
            "id": ticket_id,
            "platform": platform.value,
            "selections": selections,
            "total_odds": round(total_odds, 2),
            "stake": stake,
            "potential_return": round(stake * total_odds, 2),
            "risk_score": self._compute_risk_score(selections),
            "risk_level": self._classify_risk(total_odds, len(selections)),
            "booking_code": f"EF-{ticket_id}",
            "created_at": datetime.utcnow().isoformat(),
        }

        return {
            "ticket": ticket,
            "research_summary": {
                "fixtures_analyzed": research_data["fixtures_analyzed"],
                "selections_made": len(selections),
            }
        }

    def _parse_ticket_intent(self, prompt: str) -> Dict[str, Any]:
        """Parse ticket-building intent from prompt keywords."""
        intent = {
            "favorites_only": any(w in prompt for w in ["favorite", "favourite", "favs", "fav teams"]),
            "over_goals": any(w in prompt for w in ["over 2.5", "over goals", "high scoring", "goals"]),
            "btts": any(w in prompt for w in ["btts", "both teams", "both to score"]),
            "low_risk": any(w in prompt for w in ["safe", "low risk", "safer", "conservative"]),
            "high_value": any(w in prompt for w in ["value", "edge", "best picks", "best"]),
        }
        return intent

    def _select_picks(
        self,
        results: List[Dict],
        intent: Dict,
        risk_level: RiskLevel,
        platform: Platform,
    ) -> List[Dict]:
        """
        Select optimal picks from research results based on intent.
        """
        selections = []
        labels = PLATFORM_LABELS.get(platform, PLATFORM_LABELS[Platform.BET365])

        for result in results:
            fixture = result["fixture"]
            probs = result["probabilities"]
            odds = result.get("market_odds", {}).get("1x2", {})
            edge = result.get("edge", {})

            if intent.get("over_goals"):
                # Select over 2.5 goals for high-probability matches
                if probs["over_2_5"] >= 0.55:
                    market_odds = self._estimate_over_odds(probs["over_2_5"])
                    selections.append({
                        "event": f"{fixture['home_team']} vs {fixture['away_team']}",
                        "home_team": fixture["home_team"],
                        "away_team": fixture["away_team"],
                        "market": labels.get("over_2.5", "Over 2.5 Goals"),
                        "odds": market_odds,
                        "probability": probs["over_2_5"],
                        "risk_level": "low" if probs["over_2_5"] > 0.70 else "medium",
                        "fixture_id": fixture["id"],
                    })

            elif intent.get("btts"):
                if probs["btts"] >= 0.55:
                    market_odds = self._estimate_btts_odds(probs["btts"])
                    selections.append({
                        "event": f"{fixture['home_team']} vs {fixture['away_team']}",
                        "home_team": fixture["home_team"],
                        "away_team": fixture["away_team"],
                        "market": labels.get("btts_yes", "Both Teams To Score"),
                        "odds": market_odds,
                        "probability": probs["btts"],
                        "risk_level": "low" if probs["btts"] > 0.70 else "medium",
                        "fixture_id": fixture["id"],
                    })

            else:
                # Default: pick most likely 1X2 outcome with edge
                best_side, best_prob, best_edge = self._find_best_1x2(probs, edge)

                if intent.get("favorites_only") and best_prob < 0.55:
                    continue
                if intent.get("low_risk") or risk_level == RiskLevel.LOW:
                    if best_prob < 0.60:
                        continue

                mkt_key = {"home_win": "1", "draw": "X", "away_win": "2"}[best_side]
                market_label = labels.get(mkt_key, mkt_key)
                raw_odds = odds.get(mkt_key, 1.0 / best_prob if best_prob > 0 else 2.0)

                selections.append({
                    "event": f"{fixture['home_team']} vs {fixture['away_team']}",
                    "home_team": fixture["home_team"],
                    "away_team": fixture["away_team"],
                    "market": market_label,
                    "odds": round(float(raw_odds), 2),
                    "probability": round(best_prob, 3),
                    "edge_pct": round(best_edge * 100, 1) if best_edge else None,
                    "risk_level": self._selection_risk(best_prob),
                    "fixture_id": fixture["id"],
                })

        # Limit to max 8 selections
        return selections[:8]

    def _find_best_1x2(self, probs: Dict, edge: Dict) -> tuple:
        """Return (side_name, probability, edge) for the best 1X2 pick."""
        candidates = [
            ("home_win", probs["home_win"], edge.get("home", 0)),
            ("draw",     probs["draw"],     edge.get("draw", 0)),
            ("away_win", probs["away_win"], edge.get("away", 0)),
        ]
        # Sort by probability * (1 + edge) for value-weighted selection
        candidates.sort(key=lambda x: x[1] * (1 + x[2]), reverse=True)
        return candidates[0]

    def _estimate_over_odds(self, prob: float) -> float:
        """Estimate decimal odds from probability with typical bookmaker margin."""
        if prob <= 0:
            return 1.91
        fair = 1.0 / prob
        margin = 0.05  # 5% margin
        return round(fair * (1 - margin), 2)

    def _estimate_btts_odds(self, prob: float) -> float:
        if prob <= 0:
            return 1.80
        fair = 1.0 / prob
        return round(fair * 0.95, 2)

    def _selection_risk(self, prob: float) -> str:
        if prob >= 0.65:
            return "low"
        elif prob >= 0.50:
            return "medium"
        return "high"

    def _compute_risk_score(self, selections: List[Dict]) -> float:
        """Aggregate risk score 0-1 for the ticket."""
        if not selections:
            return 0.5
        avg_prob = sum(s.get("probability", 0.5) for s in selections) / len(selections)
        return round(1 - avg_prob, 2)

    def _classify_risk(self, total_odds: float, num_selections: int) -> str:
        if total_odds < 3.0 or num_selections <= 2:
            return "low"
        elif total_odds < 10.0 or num_selections <= 5:
            return "medium"
        return "high"
