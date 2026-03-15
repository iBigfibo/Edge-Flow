"""
EdgeFlow AI — Cross-Platform Ticket Converter
Maps markets and odds between sportsbooks and prediction market platforms.
"""

from typing import Any, Dict, List, Optional
from app.schemas.models import Platform, OddsFormat


# ── Canonical market names ────────────────────────────────────────────────────

# Each platform's market name maps to a canonical key
MARKET_CANONICAL_MAP = {
    # 1X2
    "1": "home_win",
    "w1": "home_win",
    "home": "home_win",
    "home win": "home_win",
    "home moneyline": "home_win",
    "home ml": "home_win",
    "x": "draw",
    "draw": "draw",
    "2": "away_win",
    "w2": "away_win",
    "away": "away_win",
    "away win": "away_win",
    "away moneyline": "away_win",
    "away ml": "away_win",

    # Totals
    "over 2.5": "over_2.5",
    "over 2.5 goals": "over_2.5",
    "total over 2.5": "over_2.5",
    "total over(2.5)": "over_2.5",
    "under 2.5": "under_2.5",
    "under 2.5 goals": "under_2.5",
    "total under 2.5": "under_2.5",
    "over 1.5": "over_1.5",
    "over 1.5 goals": "over_1.5",
    "over 0.5": "over_0.5",
    "over 0.5 goals": "over_0.5",

    # BTTS
    "btts yes": "btts_yes",
    "btts - yes": "btts_yes",
    "both teams to score": "btts_yes",
    "both teams score": "btts_yes",
    "gg": "btts_yes",
    "both to score - yes": "btts_yes",
    "btts no": "btts_no",
    "ng": "btts_no",

    # Double chance
    "1x": "dc_1x",
    "x2": "dc_x2",
    "12": "dc_12",
}

# Canonical → platform-specific label
PLATFORM_MARKET_LABELS: Dict[Platform, Dict[str, str]] = {
    Platform.BET365: {
        "home_win": "1",
        "draw": "X",
        "away_win": "2",
        "over_2.5": "Over 2.5 Goals",
        "under_2.5": "Under 2.5 Goals",
        "over_1.5": "Over 1.5 Goals",
        "over_0.5": "Over 0.5 Goals",
        "btts_yes": "Both Teams To Score",
        "btts_no": "No Both Teams To Score",
        "dc_1x": "1X",
        "dc_x2": "X2",
        "dc_12": "12",
    },
    Platform.PINNACLE: {
        "home_win": "Home",
        "draw": "Draw",
        "away_win": "Away",
        "over_2.5": "Over 2.5",
        "under_2.5": "Under 2.5",
        "over_1.5": "Over 1.5",
        "over_0.5": "Over 0.5",
        "btts_yes": "BTTS Yes",
        "btts_no": "BTTS No",
        "dc_1x": "1X",
        "dc_x2": "X2",
        "dc_12": "12",
    },
    Platform.DRAFTKINGS: {
        "home_win": "Home ML",
        "draw": "Draw",
        "away_win": "Away ML",
        "over_2.5": "Total Over 2.5",
        "under_2.5": "Total Under 2.5",
        "over_1.5": "Total Over 1.5",
        "over_0.5": "Total Over 0.5",
        "btts_yes": "Both Teams Score Yes",
        "btts_no": "Both Teams Score No",
        "dc_1x": "Home/Draw",
        "dc_x2": "Draw/Away",
        "dc_12": "Home/Away",
    },
    Platform.FANDUEL: {
        "home_win": "Home Moneyline",
        "draw": "Draw",
        "away_win": "Away Moneyline",
        "over_2.5": "Over 2.5",
        "under_2.5": "Under 2.5",
        "over_1.5": "Over 1.5",
        "over_0.5": "Over 0.5",
        "btts_yes": "Both Teams to Score",
        "btts_no": "Not Both Teams to Score",
        "dc_1x": "Home or Draw",
        "dc_x2": "Draw or Away",
        "dc_12": "Home or Away",
    },
    Platform.STAKE: {
        "home_win": "1",
        "draw": "X",
        "away_win": "2",
        "over_2.5": "Over 2.5 Goals",
        "under_2.5": "Under 2.5 Goals",
        "over_1.5": "Over 1.5 Goals",
        "over_0.5": "Over 0.5 Goals",
        "btts_yes": "GG",
        "btts_no": "NG",
        "dc_1x": "1X",
        "dc_x2": "X2",
        "dc_12": "12",
    },
    Platform.ONEXBET: {
        "home_win": "W1",
        "draw": "X",
        "away_win": "W2",
        "over_2.5": "Total Over(2.5)",
        "under_2.5": "Total Under(2.5)",
        "over_1.5": "Total Over(1.5)",
        "over_0.5": "Total Over(0.5)",
        "btts_yes": "Both to Score - Yes",
        "btts_no": "Both to Score - No",
        "dc_1x": "1X",
        "dc_x2": "X2",
        "dc_12": "12",
    },
}

# Prediction market cross-platform mappings
PREDICTION_MARKET_CANONICAL_PATTERNS = [
    # Fed rates
    ("fed", "rate", "cut"),
    # Bitcoin price
    ("bitcoin", "btc", "price"),
    # Elections
    ("election", "wins", "president", "prime minister"),
    # Sports outcomes
    ("wins", "championship", "super bowl", "nba finals"),
]


class PlatformConverter:
    """
    Converts tickets between sportsbook platforms
    and positions between prediction market platforms.
    """

    def convert_ticket(
        self,
        ticket: Dict,
        target_platform: Platform,
        target_odds_format: OddsFormat = OddsFormat.DECIMAL,
    ) -> Dict:
        """
        Convert a ticket from its current platform to the target platform.
        """
        source_platform = Platform(ticket.get("platform", "bet365"))
        converted_selections = []
        unmapped = []

        for sel in ticket.get("selections", []):
            canonical = self._to_canonical(sel.get("market", ""))
            if canonical:
                target_label = PLATFORM_MARKET_LABELS.get(target_platform, {}).get(canonical)
                if target_label:
                    converted_sel = {
                        **sel,
                        "market": target_label,
                        "odds": self._convert_odds(
                            sel.get("odds", 2.0),
                            OddsFormat.DECIMAL,
                            target_odds_format,
                        ),
                    }
                    converted_selections.append(converted_sel)
                else:
                    unmapped.append(sel.get("market"))
                    converted_selections.append({**sel, "market": f"[Unsupported on {target_platform.value}]"})
            else:
                unmapped.append(sel.get("market"))
                converted_selections.append({**sel, "market": f"[Unknown: {sel.get('market')}]"})

        return {
            "original_platform": source_platform.value,
            "target_platform": target_platform.value,
            "odds_format": target_odds_format.value,
            "ticket": {
                **ticket,
                "platform": target_platform.value,
                "selections": converted_selections,
            },
            "unmapped_markets": unmapped,
            "mapping_success_rate": round(
                (len(converted_selections) - len(unmapped)) / max(len(converted_selections), 1), 2
            ),
        }

    def convert_prediction_positions(
        self,
        positions: List[Dict],
        source_platform: str,
        target_platform: str,
    ) -> Dict:
        """
        Map prediction market positions between platforms (e.g. Polymarket → Kalshi).
        Uses semantic matching on market titles.
        """
        matched = []
        unmatched = []

        for pos in positions:
            match = self._find_equivalent_market(pos, source_platform, target_platform)
            if match:
                matched.append({
                    "original": pos,
                    "equivalent": match,
                    "match_confidence": match.get("match_confidence", 0.5),
                })
            else:
                unmatched.append(pos)

        return {
            "source_platform": source_platform,
            "target_platform": target_platform,
            "total_positions": len(positions),
            "matched": len(matched),
            "unmatched": len(unmatched),
            "converted_positions": matched,
            "unmatched_positions": unmatched,
        }

    # ── Odds Conversion ───────────────────────────────────────────────────────

    def _convert_odds(
        self,
        odds: float,
        from_format: OddsFormat,
        to_format: OddsFormat,
    ) -> Any:
        """Convert odds between decimal, fractional, and American formats."""
        if from_format == to_format:
            return odds

        # First convert to decimal
        if from_format == OddsFormat.AMERICAN:
            decimal = self._american_to_decimal(odds)
        elif from_format == OddsFormat.FRACTIONAL:
            decimal = self._fractional_to_decimal(str(odds))
        else:
            decimal = odds

        # Then to target
        if to_format == OddsFormat.AMERICAN:
            return self._decimal_to_american(decimal)
        elif to_format == OddsFormat.FRACTIONAL:
            return self._decimal_to_fractional(decimal)
        return round(decimal, 2)

    def _american_to_decimal(self, american: float) -> float:
        if american > 0:
            return round(1 + american / 100, 2)
        return round(1 + 100 / abs(american), 2)

    def _decimal_to_american(self, decimal: float) -> int:
        if decimal >= 2.0:
            return int((decimal - 1) * 100)
        return int(-100 / (decimal - 1))

    def _fractional_to_decimal(self, fractional: str) -> float:
        try:
            if "/" in fractional:
                num, den = fractional.split("/")
                return round(1 + int(num) / int(den), 2)
        except Exception:
            pass
        return 2.0

    def _decimal_to_fractional(self, decimal: float) -> str:
        from fractions import Fraction
        frac = Fraction(decimal - 1).limit_denominator(100)
        return f"{frac.numerator}/{frac.denominator}"

    # ── Market Name Resolution ────────────────────────────────────────────────

    def _to_canonical(self, market_name: str) -> Optional[str]:
        """Resolve a platform-specific market name to canonical key."""
        return MARKET_CANONICAL_MAP.get(market_name.lower().strip())

    def _find_equivalent_market(
        self,
        position: Dict,
        source: str,
        target: str,
    ) -> Optional[Dict]:
        """
        Semantic matching for prediction markets.
        In production: use embedding similarity.
        In MVP: keyword matching.
        """
        title = position.get("market_title", "").lower()

        # Mock mapping for demo: Polymarket ↔ Kalshi on Fed rates
        if "fed" in title and "rate" in title:
            if target == "kalshi":
                return {
                    "market_id": "KXFED-25MAR-T4.75",
                    "market_title": "Fed Funds Rate Above 4.75% After March Meeting",
                    "platform": "kalshi",
                    "note": "Equivalent Kalshi market found",
                    "match_confidence": 0.85,
                }
        if "bitcoin" in title or "btc" in title:
            if target == "kalshi":
                return {
                    "market_id": "KXBTC-100K",
                    "market_title": "Bitcoin Reaches $100K",
                    "platform": "kalshi",
                    "note": "Equivalent Kalshi market found",
                    "match_confidence": 0.78,
                }
        return None
