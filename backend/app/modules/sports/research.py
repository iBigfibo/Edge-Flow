"""
EdgeFlow AI — Sports Research Engine
Fetches fixtures, team stats, H2H data, and computes AI probability estimates.
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
import httpx

from app.core.config import settings
from app.schemas.models import (
    Fixture, Team, HeadToHead, ResearchResult, ResearchRequest
)


# ── Market name normalizer ────────────────────────────────────────────────────

MARKET_LABELS = {
    "1": "Home Win",
    "X": "Draw",
    "2": "Away Win",
    "over_2.5": "Over 2.5 Goals",
    "btts_yes": "Both Teams To Score",
}


class SportsResearchEngine:
    """
    Fetches today's (or any date's) fixtures from API-Football,
    augments them with statistics, and produces AI probability estimates.
    """

    BASE_URL = "https://v3.football.api-sports.io"

    def __init__(self):
        self.headers = {
            "x-apisports-key": settings.API_FOOTBALL_KEY,
        }

    # ── Public API ────────────────────────────────────────────────────────────

    async def research(self, prompt: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry: fetch fixtures, analyze, return research results.
        """
        target_date = params.get("date", str(date.today()))
        competition = params.get("competition")
        league_id = self._resolve_league(competition)

        fixtures = await self.get_fixtures(target_date, league_id)
        results = []

        for fixture in fixtures[:10]:  # Cap at 10 to avoid API overload in MVP
            stats = await self.get_team_stats(
                fixture["home_team_id"],
                fixture["away_team_id"],
                league_id or fixture.get("league_id"),
                fixture.get("season", datetime.now().year)
            )
            h2h = await self.get_h2h(fixture["home_team_id"], fixture["away_team_id"])
            odds = await self.get_odds(fixture["id"])

            result = self._compute_research(fixture, stats, h2h, odds)
            results.append(result)

        # Sort by confidence descending
        results.sort(key=lambda r: r["confidence"], reverse=True)

        return {
            "date": target_date,
            "competition": competition or "All",
            "fixtures_analyzed": len(results),
            "results": results,
        }

    async def get_fixtures(self, target_date: str, league_id: Optional[int] = None) -> List[Dict]:
        """Fetch fixtures for a given date."""
        params = {"date": target_date, "timezone": "UTC"}
        if league_id:
            params["league"] = league_id

        data = await self._api_get("/fixtures", params)
        fixtures = data.get("response", [])

        return [self._normalize_fixture(f) for f in fixtures]

    async def get_team_stats(
        self,
        home_id: int,
        away_id: int,
        league_id: Optional[int],
        season: int
    ) -> Dict:
        """Fetch stats for both teams."""
        if not league_id:
            return {}

        home_data = await self._api_get("/teams/statistics", {
            "team": home_id,
            "league": league_id,
            "season": season,
        })
        away_data = await self._api_get("/teams/statistics", {
            "team": away_id,
            "league": league_id,
            "season": season,
        })

        return {
            "home": self._parse_team_stats(home_data.get("response", {})),
            "away": self._parse_team_stats(away_data.get("response", {})),
        }

    async def get_h2h(self, home_id: int, away_id: int) -> Dict:
        """Fetch head-to-head record."""
        data = await self._api_get("/fixtures/headtohead", {
            "h2h": f"{home_id}-{away_id}",
            "last": 10,
        })
        return self._parse_h2h(data.get("response", []), home_id)

    async def get_odds(self, fixture_id: int) -> Dict:
        """Fetch pre-match odds."""
        data = await self._api_get("/odds", {
            "fixture": fixture_id,
            "bookmaker": 6,  # Bet365 bookmaker ID in API-Football
        })
        return self._parse_odds(data.get("response", []))

    # ── Probability Model ─────────────────────────────────────────────────────

    def _compute_research(
        self,
        fixture: Dict,
        stats: Dict,
        h2h: Dict,
        odds: Dict,
    ) -> Dict:
        """
        Core probability model.
        Combines team form, H2H, and home advantage into probability estimates.
        Compares with market odds to find edge.
        """
        home = stats.get("home", {})
        away = stats.get("away", {})

        # ── Base probability from form ────────────────────────────────────────
        home_form_score = self._form_to_score(home.get("form", ""))
        away_form_score = self._form_to_score(away.get("form", ""))

        # Home advantage boost
        home_advantage = 0.08

        home_win_raw = 0.33 + (home_form_score - away_form_score) * 0.15 + home_advantage
        away_win_raw = 0.33 - (home_form_score - away_form_score) * 0.15 - home_advantage
        draw_raw = 1.0 - home_win_raw - away_win_raw

        # ── H2H adjustment ────────────────────────────────────────────────────
        if h2h.get("total_games", 0) >= 3:
            h2h_home_rate = h2h.get("home_win_rate", 0.33)
            h2h_away_rate = h2h.get("away_win_rate", 0.33)
            # Blend 70% form, 30% H2H
            home_win_raw = 0.7 * home_win_raw + 0.3 * h2h_home_rate
            away_win_raw = 0.7 * away_win_raw + 0.3 * h2h_away_rate
            draw_raw = 1.0 - home_win_raw - away_win_raw

        # ── Goals model ───────────────────────────────────────────────────────
        home_goals_avg = home.get("goals_scored_avg", 1.3)
        away_goals_avg = away.get("goals_scored_avg", 1.1)
        home_concede_avg = home.get("goals_conceded_avg", 1.1)
        away_concede_avg = away.get("goals_conceded_avg", 1.3)

        expected_home_goals = (home_goals_avg + away_concede_avg) / 2
        expected_away_goals = (away_goals_avg + home_concede_avg) / 2
        expected_total_goals = expected_home_goals + expected_away_goals

        # Rough Poisson approximation for over 2.5
        over_2_5_prob = self._poisson_over(expected_total_goals, 2.5)
        btts_prob = self._btts_probability(expected_home_goals, expected_away_goals)

        # Normalize win probabilities
        total = home_win_raw + draw_raw + away_win_raw
        home_prob = max(0.05, min(0.90, home_win_raw / total))
        draw_prob = max(0.05, min(0.60, draw_raw / total))
        away_prob = max(0.05, min(0.90, away_win_raw / total))

        # ── Edge calculation ──────────────────────────────────────────────────
        edge = {}
        implied = {}
        market_odds = odds.get("1x2", {})

        if market_odds:
            for key, prob, label in [("1", home_prob, "home"), ("X", draw_prob, "draw"), ("2", away_prob, "away")]:
                mkt_odds = market_odds.get(key)
                if mkt_odds:
                    impl_prob = 1.0 / mkt_odds
                    implied[label] = round(impl_prob, 3)
                    edge[label] = round(prob - impl_prob, 3)

        # ── Best recommendation ───────────────────────────────────────────────
        best_edge = max(edge.items(), key=lambda x: x[1]) if edge else None
        recommendation = None
        if best_edge and best_edge[1] > settings.MIN_EDGE_THRESHOLD:
            recommendation = f"{best_edge[0].title()} Win (Edge: +{best_edge[1]*100:.1f}%)"

        # Confidence based on data quality
        data_quality = min(1.0, (
            (0.3 if home.get("form") else 0) +
            (0.3 if away.get("form") else 0) +
            (0.2 if h2h.get("total_games", 0) >= 3 else 0) +
            (0.2 if market_odds else 0)
        ))

        return {
            "fixture": {
                "id": fixture["id"],
                "home_team": fixture["home_team"],
                "away_team": fixture["away_team"],
                "competition": fixture.get("competition", "Unknown"),
                "kickoff": fixture.get("kickoff"),
            },
            "probabilities": {
                "home_win": round(home_prob, 3),
                "draw": round(draw_prob, 3),
                "away_win": round(away_prob, 3),
                "over_2_5": round(over_2_5_prob, 3),
                "btts": round(btts_prob, 3),
            },
            "expected_goals": {
                "home": round(expected_home_goals, 2),
                "away": round(expected_away_goals, 2),
                "total": round(expected_total_goals, 2),
            },
            "market_odds": market_odds,
            "implied_probabilities": implied,
            "edge": edge,
            "h2h": h2h,
            "team_form": {
                "home": home.get("form", "N/A"),
                "away": away.get("form", "N/A"),
            },
            "recommendation": recommendation,
            "confidence": round(data_quality, 2),
        }

    # ── Helper Methods ────────────────────────────────────────────────────────

    def _form_to_score(self, form: str) -> float:
        """Convert form string (e.g. 'WWDLW') to 0-1 score."""
        if not form:
            return 0.5
        points = {"W": 3, "D": 1, "L": 0}
        recent = form[-5:]
        total = sum(points.get(c, 1) for c in recent)
        return total / (len(recent) * 3) if recent else 0.5

    def _poisson_over(self, expected: float, threshold: float) -> float:
        """Approximate probability of total goals > threshold using Poisson."""
        import math
        # P(X > k) = 1 - P(X <= k)
        k = int(threshold)
        prob_under_or_equal = sum(
            (expected ** i * math.exp(-expected)) / math.factorial(i)
            for i in range(k + 1)
        )
        return round(max(0, min(1, 1 - prob_under_or_equal)), 3)

    def _btts_probability(self, home_xg: float, away_xg: float) -> float:
        """Probability both teams score (Poisson: P(home>=1) * P(away>=1))."""
        import math
        p_home_scores = 1 - math.exp(-home_xg)
        p_away_scores = 1 - math.exp(-away_xg)
        return round(p_home_scores * p_away_scores, 3)

    def _normalize_fixture(self, f: Dict) -> Dict:
        fixture_data = f.get("fixture", {})
        teams = f.get("teams", {})
        league = f.get("league", {})
        return {
            "id": fixture_data.get("id"),
            "home_team": teams.get("home", {}).get("name", "Home"),
            "home_team_id": teams.get("home", {}).get("id"),
            "away_team": teams.get("away", {}).get("name", "Away"),
            "away_team_id": teams.get("away", {}).get("id"),
            "competition": league.get("name", "Unknown"),
            "league_id": league.get("id"),
            "season": league.get("season"),
            "kickoff": fixture_data.get("date"),
            "venue": fixture_data.get("venue", {}).get("name"),
        }

    def _parse_team_stats(self, stats: Dict) -> Dict:
        if not stats:
            return {}
        goals = stats.get("goals", {})
        fixtures = stats.get("fixtures", {})
        played = fixtures.get("played", {}).get("total", 1) or 1
        form = stats.get("form", "")
        return {
            "form": form,
            "goals_scored_avg": goals.get("for", {}).get("average", {}).get("total", 0) or 0,
            "goals_conceded_avg": goals.get("against", {}).get("average", {}).get("total", 0) or 0,
            "win_rate": fixtures.get("wins", {}).get("total", 0) / played,
        }

    def _parse_h2h(self, matches: list, home_id: int) -> Dict:
        if not matches:
            return {"total_games": 0, "home_wins": 0, "draws": 0, "away_wins": 0}
        home_wins = draws = away_wins = 0
        total_goals = 0
        for m in matches:
            score = m.get("score", {}).get("fulltime", {})
            home_score = score.get("home", 0) or 0
            away_score = score.get("away", 0) or 0
            total_goals += home_score + away_score
            home_team_id = m.get("teams", {}).get("home", {}).get("id")
            if home_score > away_score:
                if home_team_id == home_id:
                    home_wins += 1
                else:
                    away_wins += 1
            elif home_score == away_score:
                draws += 1
            else:
                if home_team_id == home_id:
                    away_wins += 1
                else:
                    home_wins += 1
        total = len(matches)
        return {
            "total_games": total,
            "home_wins": home_wins,
            "draws": draws,
            "away_wins": away_wins,
            "home_win_rate": round(home_wins / total, 3) if total else 0,
            "away_win_rate": round(away_wins / total, 3) if total else 0,
            "avg_goals": round(total_goals / total, 2) if total else 0,
        }

    def _parse_odds(self, odds_data: list) -> Dict:
        if not odds_data:
            return {}
        for bookmaker in odds_data:
            for bet in bookmaker.get("bookmakers", [{}])[0].get("bets", []):
                if bet.get("name") == "Match Winner":
                    result = {}
                    for v in bet.get("values", []):
                        result[v["value"]] = float(v["odd"])
                    return {"1x2": result}
        return {}

    async def _api_get(self, endpoint: str, params: Dict) -> Dict:
        """Make authenticated GET request to API-Football."""
        # In MVP: return mock data if no API key configured
        if not settings.API_FOOTBALL_KEY or settings.API_FOOTBALL_KEY == "":
            return self._mock_response(endpoint, params)

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}{endpoint}",
                headers=self.headers,
                params=params,
            )
            resp.raise_for_status()
            return resp.json()

    def _resolve_league(self, competition: Optional[str]) -> Optional[int]:
        """Map competition name to API-Football league ID."""
        if not competition:
            return None
        league_map = {
            "premier league": 39,
            "la liga": 140,
            "bundesliga": 78,
            "serie a": 135,
            "ligue 1": 61,
            "champions league": 2,
            "europa league": 3,
            "mls": 253,
        }
        return league_map.get(competition.lower())

    def _mock_response(self, endpoint: str, params: Dict) -> Dict:
        """Return realistic mock data for demo/dev purposes."""
        if "fixtures" in endpoint and "headtohead" not in endpoint:
            return {
                "response": [
                    {
                        "fixture": {"id": 1001, "date": "2025-01-15T20:00:00+00:00", "venue": {"name": "Emirates Stadium"}},
                        "league": {"id": 39, "name": "Premier League", "season": 2024},
                        "teams": {
                            "home": {"id": 42, "name": "Arsenal"},
                            "away": {"id": 33, "name": "Manchester United"},
                        }
                    },
                    {
                        "fixture": {"id": 1002, "date": "2025-01-15T21:00:00+00:00", "venue": {"name": "Anfield"}},
                        "league": {"id": 39, "name": "Premier League", "season": 2024},
                        "teams": {
                            "home": {"id": 40, "name": "Liverpool"},
                            "away": {"id": 50, "name": "Manchester City"},
                        }
                    },
                    {
                        "fixture": {"id": 1003, "date": "2025-01-15T19:45:00+00:00", "venue": {"name": "Allianz Arena"}},
                        "league": {"id": 78, "name": "Bundesliga", "season": 2024},
                        "teams": {
                            "home": {"id": 157, "name": "Bayern Munich"},
                            "away": {"id": 165, "name": "Borussia Dortmund"},
                        }
                    },
                ]
            }
        elif "statistics" in endpoint:
            return {
                "response": {
                    "form": "WWWDW",
                    "goals": {
                        "for": {"average": {"total": "2.3"}},
                        "against": {"average": {"total": "0.9"}},
                    },
                    "fixtures": {
                        "played": {"total": 20},
                        "wins": {"total": 14},
                        "draws": {"total": 4},
                        "loses": {"total": 2},
                    }
                }
            }
        elif "headtohead" in endpoint:
            return {
                "response": [
                    {"score": {"fulltime": {"home": 2, "away": 1}}, "teams": {"home": {"id": 42}}},
                    {"score": {"fulltime": {"home": 0, "away": 0}}, "teams": {"home": {"id": 42}}},
                    {"score": {"fulltime": {"home": 3, "away": 1}}, "teams": {"home": {"id": 42}}},
                    {"score": {"fulltime": {"home": 1, "away": 2}}, "teams": {"home": {"id": 42}}},
                    {"score": {"fulltime": {"home": 2, "away": 0}}, "teams": {"home": {"id": 42}}},
                ]
            }
        elif "odds" in endpoint:
            return {
                "response": [{
                    "bookmakers": [{
                        "bets": [{
                            "name": "Match Winner",
                            "values": [
                                {"value": "1", "odd": "1.72"},
                                {"value": "X", "odd": "3.60"},
                                {"value": "2", "odd": "4.80"},
                            ]
                        }]
                    }]
                }]
            }
        return {"response": []}
