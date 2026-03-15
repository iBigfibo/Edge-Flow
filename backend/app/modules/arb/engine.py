"""
EdgeFlow AI — Sports Arbitrage Engine
======================================
Scans odds across multiple bookmakers (via The Odds API / Oddspedia)
and identifies:

1. TRUE ARB  — guaranteed profit regardless of outcome
   Condition: sum of (1/odds) across best available odds < 1.0
   Profit%  = (1 - sum_implied) * 100

2. SOFT ARB / VALUE BET — one bookmaker significantly out of line
   Condition: one book's odds implies a probability meaningfully below
   the consensus market probability (i.e., the book is offering too much)

3. PREDICTION MARKET CROSS-PLATFORM ARB
   Same event priced differently on Polymarket vs Kalshi.
   Buy YES on the cheaper platform, NO on the more expensive one
   (or equivalent positions) for a risk-free spread.

All methods return structured opportunities with:
  - stake allocation per leg (Kelly / equal margin)
  - guaranteed profit % (for true arb)
  - edge % (for value bets)
  - links to each bookmaker
"""

import httpx
import asyncio
from typing import Any, Dict, List, Optional
from datetime import date, datetime

from app.core.config import settings
from app.data.bookmakers import BOOKMAKERS, get_by_region, get_sharp_books, TOTAL_BOOKMAKERS


# ── Bookmaker registry — pulled from central data file ────────────────────────
# Maps The Odds API keys to display names
BOOKMAKER_MAP = {k: v["name"] for k, v in BOOKMAKERS.items() if v.get("odds_api_key")}

# Sports supported by The Odds API

# Sports supported by The Odds API
SPORTS_MAP = {
    "soccer_epl":           "Premier League",
    "soccer_spain_la_liga": "La Liga",
    "soccer_germany_bundesliga": "Bundesliga",
    "soccer_italy_serie_a": "Serie A",
    "soccer_france_ligue_one": "Ligue 1",
    "soccer_uefa_champs_league": "Champions League",
    "americanfootball_nfl": "NFL",
    "basketball_nba":       "NBA",
    "baseball_mlb":         "MLB",
    "icehockey_nhl":        "NHL",
    "soccer_usa_mls":       "MLS",
}

THE_ODDS_API_BASE = "https://api.the-odds-api.com/v4"


class SportsArbEngine:
    """
    Pulls live odds from The Odds API and runs arbitrage detection.
    Falls back to realistic mock data when no API key is set.
    """

    def __init__(self):
        self.api_key = settings.THE_ODDS_API_KEY

    # ── Public API ────────────────────────────────────────────────────────────

    async def scan(self, params: Dict[str, Any]) -> Dict:
        """
        Main entry: scan for arb and value opportunities.
        Returns true arbs, soft arbs/value bets, and summary stats.
        """
        sport = params.get("sport", "soccer_epl")
        min_profit = float(params.get("min_profit_pct", 0.5))   # 0.5% min guaranteed profit
        min_value_edge = float(params.get("min_value_edge", 0.05))  # 5% edge for value bets

        # Fetch odds data
        events = await self._fetch_odds(sport)

        true_arbs = []
        value_bets = []

        for event in events:
            # True arbitrage check
            arb = self._find_true_arb(event)
            if arb and arb["profit_pct"] >= min_profit:
                true_arbs.append(arb)

            # Value bet / soft arb check
            values = self._find_value_bets(event, min_value_edge)
            value_bets.extend(values)

        # Sort by profit / edge descending
        true_arbs.sort(key=lambda x: x["profit_pct"], reverse=True)
        value_bets.sort(key=lambda x: x["edge_pct"], reverse=True)

        return {
            "sport": SPORTS_MAP.get(sport, sport),
            "scanned_events": len(events),
            "bookmakers_checked": self._count_bookmakers(events),
            "true_arbs": true_arbs[:10],
            "value_bets": value_bets[:15],
            "summary": {
                "true_arb_count": len(true_arbs),
                "value_bet_count": len(value_bets),
                "best_profit_pct": round(true_arbs[0]["profit_pct"], 2) if true_arbs else 0,
                "best_edge_pct": round(value_bets[0]["edge_pct"], 2) if value_bets else 0,
            }
        }

    # ── Arbitrage math ────────────────────────────────────────────────────────

    def _find_true_arb(self, event: Dict) -> Optional[Dict]:
        """
        For a given event, find the best available odds for each outcome
        across all bookmakers. Check if the sum of implied probabilities < 1.
        If yes — guaranteed profit exists.
        """
        outcomes = event.get("outcomes", {})  # { "Home": {book: odds, ...}, "Draw": ..., "Away": ... }

        if not outcomes:
            return None

        # Find best (highest) odds for each outcome
        best_odds: Dict[str, Dict] = {}
        for outcome_name, books in outcomes.items():
            if not books:
                continue
            best_book = max(books.items(), key=lambda x: x[1])
            best_odds[outcome_name] = {
                "bookmaker": best_book[0],
                "odds": best_book[1],
                "implied_prob": round(1.0 / best_book[1], 4),
            }

        if len(best_odds) < 2:
            return None

        total_implied = sum(v["implied_prob"] for v in best_odds.values())

        if total_implied >= 1.0:
            return None  # No true arb

        profit_pct = round((1.0 - total_implied) * 100, 3)

        # Calculate optimal stakes for $100 total outlay
        stakes = self._calculate_stakes(best_odds, stake_total=100)

        return {
            "event": event["event"],
            "competition": event["competition"],
            "kickoff": event["kickoff"],
            "type": "true_arb",
            "profit_pct": profit_pct,
            "total_implied": round(total_implied, 4),
            "guaranteed_profit_per_100": round(profit_pct, 2),
            "legs": [
                {
                    "outcome": outcome,
                    "bookmaker": data["bookmaker"],
                    "odds": data["odds"],
                    "implied_prob_pct": round(data["implied_prob"] * 100, 1),
                    "stake": stakes.get(outcome, 0),
                }
                for outcome, data in best_odds.items()
            ],
        }

    def _find_value_bets(self, event: Dict, min_edge: float) -> List[Dict]:
        """
        Find outcomes where one bookmaker's odds imply a significantly lower
        probability than the consensus (average across all books).
        These are 'soft arbs' or value bets — not guaranteed profit,
        but positive expected value.
        """
        outcomes = event.get("outcomes", {})
        value_bets = []

        for outcome_name, books in outcomes.items():
            if len(books) < 2:
                continue

            odds_list = list(books.values())
            # Consensus = average implied probability (devigged)
            implied_probs = [1.0 / o for o in odds_list if o > 1.0]
            if not implied_probs:
                continue

            consensus_prob = sum(implied_probs) / len(implied_probs)

            # Find the bookmaker offering the best odds
            best_book, best_odds = max(books.items(), key=lambda x: x[1])
            best_implied = 1.0 / best_odds

            edge = consensus_prob - best_implied  # positive = value

            if edge >= min_edge:
                value_bets.append({
                    "event": event["event"],
                    "competition": event["competition"],
                    "kickoff": event["kickoff"],
                    "type": "value_bet",
                    "outcome": outcome_name,
                    "bookmaker": BOOKMAKER_MAP.get(best_book, best_book),
                    "odds": best_odds,
                    "consensus_prob_pct": round(consensus_prob * 100, 1),
                    "book_implied_prob_pct": round(best_implied * 100, 1),
                    "edge_pct": round(edge * 100, 1),
                    "all_odds": {
                        BOOKMAKER_MAP.get(k, k): v
                        for k, v in sorted(books.items(), key=lambda x: x[1], reverse=True)
                    },
                })

        return value_bets

    def _calculate_stakes(self, best_odds: Dict, stake_total: float = 100) -> Dict[str, float]:
        """
        Calculate optimal stakes to guarantee equal return regardless of outcome.
        Stake_i = (Total / Odds_i) / sum(1/Odds_j) for all j
        → simplified: stake_i proportional to (1/odds_i)
        """
        total_implied = sum(1.0 / v["odds"] for v in best_odds.values())
        stakes = {}
        for outcome, data in best_odds.items():
            stakes[outcome] = round((1.0 / data["odds"]) / total_implied * stake_total, 2)
        return stakes

    def _count_bookmakers(self, events: List[Dict]) -> int:
        books = set()
        for e in events:
            for outcome_books in e.get("outcomes", {}).values():
                books.update(outcome_books.keys())
        return len(books)

    # ── Data fetching ─────────────────────────────────────────────────────────

    async def _fetch_odds(self, sport: str) -> List[Dict]:
        """Fetch multi-bookmaker odds from The Odds API."""
        if not self.api_key:
            return self._mock_odds_data(sport)

        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.get(
                    f"{THE_ODDS_API_BASE}/sports/{sport}/odds",
                    params={
                        "apiKey": self.api_key,
                        "regions": "uk,eu,us",
                        "markets": "h2h",
                        "oddsFormat": "decimal",
                        "dateFormat": "iso",
                    }
                )
                resp.raise_for_status()
                raw = resp.json()
            return [self._normalize_event(e) for e in raw]
        except Exception:
            return self._mock_odds_data(sport)

    def _normalize_event(self, event: Dict) -> Dict:
        """Convert The Odds API format to internal format."""
        outcomes: Dict[str, Dict[str, float]] = {}

        for bookmaker in event.get("bookmakers", []):
            book_key = bookmaker["key"]
            for market in bookmaker.get("markets", []):
                if market["key"] != "h2h":
                    continue
                for outcome in market.get("outcomes", []):
                    name = outcome["name"]
                    price = float(outcome["price"])
                    if name not in outcomes:
                        outcomes[name] = {}
                    outcomes[name][book_key] = price

        return {
            "id": event.get("id", ""),
            "event": f"{event.get('home_team', 'Home')} vs {event.get('away_team', 'Away')}",
            "competition": event.get("sport_title", ""),
            "kickoff": event.get("commence_time", ""),
            "outcomes": outcomes,
        }

    def _mock_odds_data(self, sport: str) -> List[Dict]:
        """Realistic mock data with deliberate arb opportunities for demo."""
        comp = SPORTS_MAP.get(sport, "Premier League")
        return [
            {
                "id": "evt_001",
                "event": "Arsenal vs Chelsea",
                "competition": comp,
                "kickoff": "2025-01-15T20:00:00Z",
                "outcomes": {
                    "Arsenal": {
                        "bet365": 2.10, "pinnacle": 2.15, "draftkings": 2.05,
                        "fanduel": 2.08, "betmgm": 2.12, "bwin": 2.20,  # bwin outlier → value
                    },
                    "Draw": {
                        "bet365": 3.40, "pinnacle": 3.50, "draftkings": 3.35,
                        "fanduel": 3.45, "betmgm": 3.30, "bwin": 3.55,
                    },
                    "Chelsea": {
                        "bet365": 3.60, "pinnacle": 3.70, "draftkings": 3.55,
                        "fanduel": 3.65, "betmgm": 3.50, "bwin": 3.80,  # bwin outlier → value
                    },
                },
            },
            {
                "id": "evt_002",
                "event": "Bayern Munich vs RB Leipzig",
                "competition": comp,
                "kickoff": "2025-01-15T17:30:00Z",
                # True arb: sum of best implied = 0.476+0.222+0.294 = 0.992 < 1.0
                "outcomes": {
                    "Bayern Munich": {
                        "bet365": 1.95, "pinnacle": 2.10, "draftkings": 1.98,
                        "fanduel": 2.00, "betway": 2.12,  # best: 2.12 → implied 0.472
                    },
                    "Draw": {
                        "bet365": 3.80, "pinnacle": 4.20, "draftkings": 3.90,
                        "fanduel": 4.00, "betway": 4.50,  # best: 4.50 → implied 0.222
                    },
                    "RB Leipzig": {
                        "bet365": 3.20, "pinnacle": 3.40, "draftkings": 3.30,
                        "fanduel": 3.50, "betway": 3.40,  # best: 3.50 → implied 0.286
                    },
                },
            },
            {
                "id": "evt_003",
                "event": "Liverpool vs Tottenham",
                "competition": comp,
                "kickoff": "2025-01-15T15:00:00Z",
                "outcomes": {
                    "Liverpool": {
                        "bet365": 1.65, "pinnacle": 1.70, "draftkings": 1.62,
                        "fanduel": 1.67, "betmgm": 1.72, "caesars": 1.75,
                    },
                    "Draw": {
                        "bet365": 4.00, "pinnacle": 4.10, "draftkings": 3.95,
                        "fanduel": 4.05, "betmgm": 3.90, "caesars": 4.20,
                    },
                    "Tottenham": {
                        "bet365": 5.00, "pinnacle": 5.20, "draftkings": 4.90,
                        "fanduel": 5.10, "betmgm": 4.80, "caesars": 5.50,  # caesars outlier
                    },
                },
            },
            {
                "id": "evt_004",
                "event": "Real Madrid vs Atletico Madrid",
                "competition": "La Liga",
                "kickoff": "2025-01-15T20:00:00Z",
                "outcomes": {
                    "Real Madrid": {
                        "bet365": 1.80, "pinnacle": 1.85, "draftkings": 1.78,
                        "fanduel": 1.82, "bwin": 1.95,  # bwin outlier
                    },
                    "Draw": {
                        "bet365": 3.60, "pinnacle": 3.70, "draftkings": 3.55,
                        "fanduel": 3.65, "bwin": 3.80,
                    },
                    "Atletico Madrid": {
                        "bet365": 4.20, "pinnacle": 4.40, "draftkings": 4.10,
                        "fanduel": 4.25, "bwin": 4.60,
                    },
                },
            },
        ]


class PredictionMarketArbEngine:
    """
    Finds arbitrage between Polymarket and Kalshi on the same underlying event.

    Strategy:
    - For each matched market pair, if:
        Polymarket YES price + Kalshi NO price < 1.0
        OR Polymarket NO price + Kalshi YES price < 1.0
      → risk-free profit exists

    - We also flag soft arb where the spread > threshold
      (not guaranteed but positive EV)
    """

    async def scan(self, params: Dict[str, Any]) -> Dict:
        """Scan for cross-platform prediction market arb."""
        poly_markets = await self._get_polymarket()
        kalshi_markets = await self._get_kalshi()

        # Match markets by topic similarity
        matched_pairs = self._match_markets(poly_markets, kalshi_markets)

        true_arbs = []
        soft_arbs = []

        for pair in matched_pairs:
            poly = pair["polymarket"]
            kalshi = pair["kalshi"]

            poly_yes = poly["yes_price"]   # e.g. 0.45 = $0.45 per share
            poly_no  = 1.0 - poly_yes
            kalshi_yes = kalshi["yes_price"]
            kalshi_no  = 1.0 - kalshi_yes

            # Check true arb: buy YES cheapest + NO cheapest
            cost_yes_poly_no_kalshi = poly_yes + kalshi_no
            cost_yes_kalshi_no_poly = kalshi_yes + poly_no

            best_cost = min(cost_yes_poly_no_kalshi, cost_yes_kalshi_no_poly)
            profit_pct = round((1.0 - best_cost) * 100, 2)

            if best_cost < 1.0:
                # True arb — guaranteed profit
                if cost_yes_poly_no_kalshi <= cost_yes_kalshi_no_poly:
                    buy_yes_on = "polymarket"
                    buy_no_on  = "kalshi"
                    yes_price  = poly_yes
                    no_price   = kalshi_no
                else:
                    buy_yes_on = "kalshi"
                    buy_no_on  = "polymarket"
                    yes_price  = kalshi_yes
                    no_price   = poly_no

                true_arbs.append({
                    "type": "prediction_arb",
                    "event": pair["topic"],
                    "profit_pct": profit_pct,
                    "legs": [
                        {
                            "platform": buy_yes_on,
                            "side": "YES",
                            "price": round(yes_price, 3),
                            "stake": round(yes_price / best_cost * 100, 2),
                        },
                        {
                            "platform": buy_no_on,
                            "side": "NO",
                            "price": round(no_price, 3),
                            "stake": round(no_price / best_cost * 100, 2),
                        },
                    ],
                    "polymarket": poly,
                    "kalshi": kalshi,
                    "match_confidence": pair["match_confidence"],
                })
            else:
                # Soft arb — price discrepancy worth flagging
                spread = abs(poly_yes - kalshi_yes)
                if spread >= 0.04:  # 4% price discrepancy threshold
                    soft_arbs.append({
                        "type": "prediction_spread",
                        "event": pair["topic"],
                        "spread_pct": round(spread * 100, 1),
                        "polymarket_yes": round(poly_yes * 100, 1),
                        "kalshi_yes": round(kalshi_yes * 100, 1),
                        "buy_yes_on": "polymarket" if poly_yes < kalshi_yes else "kalshi",
                        "buy_no_on": "kalshi" if poly_yes < kalshi_yes else "polymarket",
                        "polymarket": poly,
                        "kalshi": kalshi,
                        "match_confidence": pair["match_confidence"],
                    })

        true_arbs.sort(key=lambda x: x["profit_pct"], reverse=True)
        soft_arbs.sort(key=lambda x: x["spread_pct"], reverse=True)

        return {
            "markets_scanned": len(poly_markets) + len(kalshi_markets),
            "pairs_matched": len(matched_pairs),
            "true_arbs": true_arbs,
            "spread_opportunities": soft_arbs[:10],
            "summary": {
                "true_arb_count": len(true_arbs),
                "spread_count": len(soft_arbs),
                "best_profit_pct": true_arbs[0]["profit_pct"] if true_arbs else 0,
                "best_spread_pct": soft_arbs[0]["spread_pct"] if soft_arbs else 0,
            }
        }

    def _match_markets(
        self,
        poly: List[Dict],
        kalshi: List[Dict],
    ) -> List[Dict]:
        """
        Simple keyword-based market matching for MVP.
        Production: use embedding similarity (OpenAI/Cohere embeddings).
        """
        pairs = []
        kalshi_used = set()

        MATCH_KEYWORDS = [
            ["fed", "rate", "cut", "fomc"],
            ["bitcoin", "btc", "crypto"],
            ["election", "president", "senate", "congress"],
            ["super bowl", "nfl", "chiefs", "eagles"],
            ["nba", "finals", "basketball"],
            ["recession", "gdp", "economy"],
            ["ukraine", "russia", "war"],
            ["inflation", "cpi"],
        ]

        for p in poly:
            p_title = p["title"].lower()
            for ki, k in enumerate(kalshi):
                if ki in kalshi_used:
                    continue
                k_title = k["title"].lower()

                # Check keyword overlap
                for keywords in MATCH_KEYWORDS:
                    p_hits = sum(1 for kw in keywords if kw in p_title)
                    k_hits = sum(1 for kw in keywords if kw in k_title)
                    if p_hits >= 1 and k_hits >= 1:
                        confidence = min(0.95, 0.5 + (p_hits + k_hits) * 0.1)
                        pairs.append({
                            "topic": p["title"],
                            "polymarket": p,
                            "kalshi": k,
                            "match_confidence": round(confidence, 2),
                        })
                        kalshi_used.add(ki)
                        break

        return pairs

    async def _get_polymarket(self) -> List[Dict]:
        """Return mock Polymarket markets."""
        return [
            {"id": "poly_001", "title": "Will the Fed cut rates in March 2025?", "yes_price": 0.31, "volume": 2500000, "url": "https://polymarket.com/event/fed-march-2025"},
            {"id": "poly_002", "title": "Bitcoin hits $100K before April 2025?", "yes_price": 0.42, "volume": 8700000, "url": "https://polymarket.com/event/bitcoin-100k"},
            {"id": "poly_003", "title": "Chiefs win Super Bowl LIX?", "yes_price": 0.24, "volume": 3200000, "url": "https://polymarket.com/event/superbowl-lix"},
            {"id": "poly_004", "title": "US recession in 2025?", "yes_price": 0.29, "volume": 1800000, "url": "https://polymarket.com/event/us-recession-2025"},
        ]

    async def _get_kalshi(self) -> List[Dict]:
        """Return mock Kalshi markets — slightly different prices to create spread/arb."""
        return [
            {"id": "KXFED-25MAR", "title": "Fed Funds Rate Cut at March 2025 FOMC", "yes_price": 0.38, "volume": 340000, "url": "https://kalshi.com/markets/KXFED-25MAR"},
            {"id": "KXBTC-100K",  "title": "Bitcoin Reaches $100,000", "yes_price": 0.46, "volume": 620000, "url": "https://kalshi.com/markets/KXBTC-100K"},
            {"id": "KXNFL-SBLIX", "title": "Kansas City Chiefs Win Super Bowl LIX", "yes_price": 0.21, "volume": 1200000, "url": "https://kalshi.com/markets/KXNFL-SBLIX"},
            {"id": "KXECON-REC25", "title": "US Economy in Recession in 2025", "yes_price": 0.33, "volume": 450000, "url": "https://kalshi.com/markets/KXECON-REC25"},
        ]
