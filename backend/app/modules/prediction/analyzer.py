"""
EdgeFlow AI — Prediction Market Analyzer
Fetches markets from Polymarket/Kalshi, computes AI probability estimates,
and flags mispriced opportunities.
"""

import httpx
import json
from typing import Any, Dict, List, Optional
import anthropic

from app.core.config import settings


# ── Fundamental probability model prompt ──────────────────────────────────────

MARKET_ANALYST_PROMPT = """You are a prediction market analyst with expertise in probability assessment.

For each market provided, estimate the true probability of the YES outcome based on:
- Historical base rates for this category of event
- Current information and trends
- Market fundamentals

Return a JSON array:
[
  {
    "market_id": "...",
    "ai_yes_probability": 0.XX,
    "reasoning": "brief explanation",
    "confidence": 0.XX
  }
]

Be calibrated. Don't overfit to dramatic narratives. Only return JSON."""


class PredictionMarketAnalyzer:
    """
    Connects to Polymarket and Kalshi APIs.
    Computes AI probability for each market.
    Identifies mispricings (edge > threshold).
    """

    POLYMARKET_BASE = "https://clob.polymarket.com"
    KALSHI_BASE = "https://trading-api.kalshi.com/trade-api/v2"

    def __init__(self):
        self.anthropic_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def find_opportunities(self, prompt: str, params: Dict) -> Dict:
        """
        Main entry: fetch markets, compute AI probs, return ranked opportunities.
        """
        min_edge = float(params.get("min_edge", settings.MIN_EDGE_THRESHOLD))
        category = params.get("category")

        # Fetch from both platforms
        poly_markets = await self._fetch_polymarket_markets(category)
        kalshi_markets = await self._fetch_kalshi_markets(category)

        all_markets = poly_markets + kalshi_markets

        if not all_markets:
            return {"opportunities": [], "message": "No markets found"}

        # Compute AI probabilities in batch
        enriched = await self._estimate_probabilities(all_markets)

        # Filter by edge threshold
        opportunities = [
            m for m in enriched
            if abs(m.get("edge", 0)) >= min_edge
        ]

        # Sort by absolute edge descending
        opportunities.sort(key=lambda x: abs(x.get("edge", 0)), reverse=True)

        return {
            "total_markets_analyzed": len(all_markets),
            "opportunities_found": len(opportunities),
            "min_edge_threshold": min_edge,
            "opportunities": opportunities[:20],  # Top 20
        }

    async def build_positions(self, prompt: str, params: Dict) -> Dict:
        """
        Build a position list from mispriced markets.
        """
        result = await self.find_opportunities(prompt, params)
        opportunities = result.get("opportunities", [])

        positions = []
        for opp in opportunities:
            edge = opp.get("edge", 0)
            side = "YES" if edge > 0 else "NO"
            ai_prob = opp.get("ai_yes_probability", 0.5)
            market_prob = opp.get("market_yes_probability", 0.5)

            # Kelly criterion for suggested stake (capped at 10%)
            kelly = self._kelly_criterion(
                ai_prob if side == "YES" else 1 - ai_prob,
                market_prob if side == "YES" else 1 - market_prob,
            )

            positions.append({
                "market_id": opp["id"],
                "market_title": opp["title"],
                "platform": opp["platform"],
                "side": side,
                "market_probability": round(market_prob * 100, 1),
                "ai_probability": round(ai_prob * 100, 1),
                "edge_pct": round(abs(edge) * 100, 1),
                "liquidity": opp.get("liquidity"),
                "suggested_stake_pct": round(kelly * 100, 1),
                "confidence": opp.get("confidence", 0.5),
                "reasoning": opp.get("reasoning", ""),
            })

        return {
            "positions": positions,
            "total_positions": len(positions),
            "summary": f"Found {len(positions)} positions with edge ≥ {params.get('min_edge', 0.05)*100:.0f}%",
        }

    # ── Internal helpers ──────────────────────────────────────────────────────

    async def _fetch_polymarket_markets(self, category: Optional[str]) -> List[Dict]:
        """Fetch active markets from Polymarket CLOB API."""
        if not settings.POLYMARKET_API_KEY:
            return self._mock_polymarket_markets()

        try:
            params = {"active": "true", "limit": 50}
            if category:
                params["tag_slug"] = category.lower()

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.POLYMARKET_BASE}/markets",
                    params=params
                )
                resp.raise_for_status()
                data = resp.json()
                markets = data.get("data", data) if isinstance(data, dict) else data

            return [self._normalize_polymarket(m) for m in markets[:25]]
        except Exception:
            return self._mock_polymarket_markets()

    async def _fetch_kalshi_markets(self, category: Optional[str]) -> List[Dict]:
        """Fetch active markets from Kalshi API."""
        if not settings.KALSHI_API_KEY:
            return self._mock_kalshi_markets()

        try:
            headers = {"Authorization": f"Bearer {settings.KALSHI_API_KEY}"}
            params = {"status": "open", "limit": 25}
            if category:
                params["category"] = category

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.KALSHI_BASE}/markets",
                    headers=headers,
                    params=params
                )
                resp.raise_for_status()
                data = resp.json()

            return [self._normalize_kalshi(m) for m in data.get("markets", [])[:25]]
        except Exception:
            return self._mock_kalshi_markets()

    async def _estimate_probabilities(self, markets: List[Dict]) -> List[Dict]:
        """
        Use Claude to estimate AI probabilities for each market.
        Batches markets to minimize API calls.
        """
        # Prepare minimal market summaries for the prompt
        market_summaries = [
            {"market_id": m["id"], "title": m["title"], "description": m.get("description", ""), "category": m.get("category")}
            for m in markets
        ]

        prompt = f"Analyze these prediction markets:\n{json.dumps(market_summaries, indent=2)}"

        response = self.anthropic_client.messages.create(
            model=settings.AI_MODEL,
            max_tokens=2000,
            system=MARKET_ANALYST_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        raw = response.content[0].text.strip()
        # Strip markdown fences
        import re
        raw = re.sub(r"```json|```", "", raw).strip()

        try:
            ai_estimates = {
                item["market_id"]: item
                for item in json.loads(raw)
            }
        except Exception:
            ai_estimates = {}

        # Merge AI estimates into market data
        enriched = []
        for m in markets:
            ai_data = ai_estimates.get(m["id"], {})
            ai_prob = ai_data.get("ai_yes_probability", m.get("market_yes_probability", 0.5))
            market_prob = m.get("market_yes_probability", 0.5)
            edge = ai_prob - market_prob

            enriched.append({
                **m,
                "ai_yes_probability": round(ai_prob, 3),
                "ai_no_probability": round(1 - ai_prob, 3),
                "edge": round(edge, 3),
                "reasoning": ai_data.get("reasoning", ""),
                "confidence": ai_data.get("confidence", 0.5),
            })

        return enriched

    def _kelly_criterion(self, ai_prob: float, market_prob: float) -> float:
        """
        Fractional Kelly criterion for position sizing.
        f = (bp - q) / b
        where b = (1/market_prob) - 1, p = ai_prob, q = 1 - ai_prob
        Capped at 0.10 (10% max stake).
        """
        if market_prob >= 1.0 or market_prob <= 0:
            return 0.01
        b = (1.0 / market_prob) - 1.0
        p = ai_prob
        q = 1 - p
        kelly = (b * p - q) / b if b > 0 else 0
        # Use half-Kelly for safety
        half_kelly = kelly * 0.5
        return max(0.01, min(0.10, half_kelly))

    def _normalize_polymarket(self, m: Dict) -> Dict:
        """Normalize Polymarket market object."""
        best_bid = m.get("best_bid", 0) or 0
        best_ask = m.get("best_ask", 0) or 0
        mid_price = (float(best_bid) + float(best_ask)) / 2 if best_bid and best_ask else 0.5

        return {
            "id": str(m.get("condition_id") or m.get("id", "")),
            "platform": "polymarket",
            "title": m.get("question") or m.get("title", ""),
            "description": m.get("description", ""),
            "category": m.get("tags", [{}])[0].get("slug") if m.get("tags") else None,
            "market_yes_probability": round(mid_price, 3),
            "market_no_probability": round(1 - mid_price, 3),
            "volume": m.get("volume_num_min", 0),
            "liquidity": m.get("liquidity_num", 0),
            "end_date": m.get("end_date_iso"),
            "url": f"https://polymarket.com/event/{m.get('slug', '')}",
        }

    def _normalize_kalshi(self, m: Dict) -> Dict:
        """Normalize Kalshi market object."""
        yes_price = m.get("yes_bid", 50) or 50
        return {
            "id": m.get("ticker", ""),
            "platform": "kalshi",
            "title": m.get("title", ""),
            "description": m.get("subtitle", ""),
            "category": m.get("category"),
            "market_yes_probability": round(yes_price / 100, 3),
            "market_no_probability": round(1 - yes_price / 100, 3),
            "volume": m.get("volume", 0),
            "liquidity": m.get("liquidity", 0),
            "end_date": m.get("expiration_time"),
            "url": f"https://kalshi.com/markets/{m.get('ticker', '')}",
        }

    def _mock_polymarket_markets(self) -> List[Dict]:
        return [
            {
                "id": "poly_001",
                "platform": "polymarket",
                "title": "Will the Fed cut rates in March 2025?",
                "description": "YES if the Federal Reserve cuts rates at the March 2025 FOMC meeting",
                "category": "finance",
                "market_yes_probability": 0.31,
                "market_no_probability": 0.69,
                "volume": 2500000,
                "liquidity": 450000,
                "end_date": "2025-03-20T00:00:00Z",
                "url": "https://polymarket.com/event/fed-march-2025",
            },
            {
                "id": "poly_002",
                "platform": "polymarket",
                "title": "Will Bitcoin hit $100K before April 2025?",
                "description": "YES if BTC/USD reaches $100,000 on any major exchange before April 1, 2025",
                "category": "crypto",
                "market_yes_probability": 0.42,
                "market_no_probability": 0.58,
                "volume": 8700000,
                "liquidity": 1200000,
                "end_date": "2025-04-01T00:00:00Z",
                "url": "https://polymarket.com/event/bitcoin-100k",
            },
            {
                "id": "poly_003",
                "platform": "polymarket",
                "title": "Will the UK general election see Labour win with a majority > 100 seats?",
                "description": "YES if Labour wins a majority greater than 100 seats",
                "category": "politics",
                "market_yes_probability": 0.68,
                "market_no_probability": 0.32,
                "volume": 1800000,
                "liquidity": 320000,
                "end_date": "2025-06-01T00:00:00Z",
                "url": "https://polymarket.com/event/uk-election-labour",
            },
        ]

    def _mock_kalshi_markets(self) -> List[Dict]:
        return [
            {
                "id": "KXFED-25MAR-T4.75",
                "platform": "kalshi",
                "title": "Fed Funds Rate Above 4.75% After March Meeting",
                "description": "Will the Fed Funds Rate be above 4.75% after the March 2025 meeting?",
                "category": "finance",
                "market_yes_probability": 0.28,
                "market_no_probability": 0.72,
                "volume": 340000,
                "liquidity": 85000,
                "end_date": "2025-03-20T00:00:00Z",
                "url": "https://kalshi.com/markets/KXFED-25MAR-T4.75",
            },
            {
                "id": "KXNFL-SBLIX",
                "platform": "kalshi",
                "title": "Chiefs win Super Bowl LIX",
                "description": "Will the Kansas City Chiefs win Super Bowl LIX?",
                "category": "sports",
                "market_yes_probability": 0.22,
                "market_no_probability": 0.78,
                "volume": 1200000,
                "liquidity": 280000,
                "end_date": "2025-02-10T00:00:00Z",
                "url": "https://kalshi.com/markets/KXNFL-SBLIX",
            },
        ]
