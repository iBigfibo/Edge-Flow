"""
EdgeFlow AI — Risk Adjustment Engine
Analyzes ticket risk and substitutes high-risk markets with safer alternatives.
"""

from typing import Any, Dict, List
from app.schemas.models import Platform, RiskLevel


# ── Market risk hierarchy (lower index = safer) ───────────────────────────────

MARKET_RISK_ORDER = [
    "dc_1x",        # Double Chance 1X — safest
    "dc_x2",        # Double Chance X2
    "dc_12",        # Double Chance 12
    "over_0.5",     # Over 0.5 Goals
    "btts_yes",     # BTTS
    "over_1.5",
    "home_win",     # Standard 1X2 — medium
    "draw",
    "away_win",
    "over_2.5",
    "over_3.5",     # High risk
    "under_2.5",
    "under_1.5",
]

# When downgrading, map to a safer canonical equivalent
RISK_DOWNGRADE_MAP = {
    "over_3.5":  "over_2.5",
    "over_2.5":  "over_1.5",
    "over_1.5":  "over_0.5",
    "away_win":  "dc_x2",    # Away Win → Double Chance Draw/Away
    "draw":      "dc_1x",    # Draw → Double Chance Home/Draw
    "home_win":  "dc_12",    # Home Win → 1 or 2 (no draw)
    "btts_yes":  "over_0.5",
}

RISK_THRESHOLDS = {
    RiskLevel.LOW:    0.65,   # Require at least 65% probability
    RiskLevel.MEDIUM: 0.50,   # Require at least 50% probability
    RiskLevel.HIGH:   0.35,   # Accept down to 35% probability
}

from app.modules.converter.converter import PLATFORM_MARKET_LABELS


class RiskAdjustmentEngine:
    """
    Adjusts ticket risk level by:
    1. Scoring each selection's risk
    2. Substituting markets on a defined safer-market hierarchy
    3. Optionally removing selections that cannot be made safe
    """

    def adjust(
        self,
        ticket: Dict,
        target_risk: RiskLevel = RiskLevel.LOW,
        preserve_events: bool = True,
    ) -> Dict:
        """
        Main entry: take a ticket and return a risk-adjusted version.
        """
        platform = Platform(ticket.get("platform", "bet365"))
        min_prob = RISK_THRESHOLDS[target_risk]
        labels = PLATFORM_MARKET_LABELS.get(platform, PLATFORM_MARKET_LABELS[Platform.BET365])

        adjusted_selections = []
        changes = []

        for sel in ticket.get("selections", []):
            original_market = sel.get("market", "")
            canonical = self._to_canonical(original_market)
            prob = sel.get("probability", 0.5)

            if prob >= min_prob and self._market_risk_level(canonical) != "high":
                # Selection is already safe enough
                adjusted_selections.append(sel)
                continue

            # Try to find a safer alternative
            safer_canonical = self._find_safer_market(canonical, prob, min_prob, target_risk)

            if safer_canonical:
                new_label = labels.get(safer_canonical, safer_canonical)
                new_odds = self._adjust_odds(sel.get("odds", 2.0), canonical, safer_canonical)
                new_prob = self._estimate_safer_prob(prob, canonical, safer_canonical)

                adjusted_sel = {
                    **sel,
                    "market": new_label,
                    "odds": new_odds,
                    "probability": new_prob,
                    "risk_level": "low" if new_prob >= 0.65 else "medium",
                }
                adjusted_selections.append(adjusted_sel)
                changes.append({
                    "event": sel.get("event", ""),
                    "original_market": original_market,
                    "new_market": new_label,
                    "reason": f"Downgraded for {target_risk.value} risk profile",
                    "odds_change": f"{sel.get('odds', 0):.2f} → {new_odds:.2f}",
                })
            elif preserve_events:
                # Add with a note but keep event in ticket
                adjusted_selections.append({
                    **sel,
                    "market": f"{original_market} [Review]",
                    "note": "Could not find safer alternative — review manually",
                })
                changes.append({
                    "event": sel.get("event", ""),
                    "original_market": original_market,
                    "new_market": "No safe alternative found",
                    "reason": "Selection flagged for manual review",
                })
            # else: drop the selection entirely

        # Recalculate ticket totals
        total_odds = 1.0
        for sel in adjusted_selections:
            total_odds *= sel.get("odds", 1.0)

        original_odds = ticket.get("total_odds", 1.0)
        stake = ticket.get("stake", 10.0)

        adjusted_ticket = {
            **ticket,
            "selections": adjusted_selections,
            "total_odds": round(total_odds, 2),
            "potential_return": round(stake * total_odds, 2),
            "risk_level": target_risk.value,
            "risk_score": round(1 - min_prob, 2),
        }

        return {
            "original_ticket": ticket,
            "adjusted_ticket": adjusted_ticket,
            "changes": changes,
            "risk_reduction": round(
                (original_odds - total_odds) / original_odds if original_odds > 1 else 0, 2
            ),
            "summary": (
                f"Adjusted {len(changes)} selection(s) to {target_risk.value} risk. "
                f"Odds reduced from {original_odds:.2f}x to {total_odds:.2f}x."
            ),
        }

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _to_canonical(self, market_name: str) -> str:
        """Map platform market name to canonical key."""
        from app.modules.converter.converter import MARKET_CANONICAL_MAP
        return MARKET_CANONICAL_MAP.get(market_name.lower().strip(), "home_win")

    def _market_risk_level(self, canonical: str) -> str:
        idx = MARKET_RISK_ORDER.index(canonical) if canonical in MARKET_RISK_ORDER else 5
        if idx <= 3:
            return "low"
        elif idx <= 7:
            return "medium"
        return "high"

    def _find_safer_market(
        self,
        canonical: str,
        current_prob: float,
        min_prob: float,
        target_risk: RiskLevel,
    ) -> str:
        """Find next safer market canonical."""
        # Walk up the downgrade chain
        current = canonical
        for _ in range(5):
            safer = RISK_DOWNGRADE_MAP.get(current)
            if not safer:
                break
            # Estimate new probability
            est_prob = self._estimate_safer_prob(current_prob, current, safer)
            if est_prob >= min_prob:
                return safer
            current = safer

        # Last resort: double chance home/draw
        if target_risk in [RiskLevel.LOW, RiskLevel.MEDIUM]:
            return "dc_1x"
        return None

    def _estimate_safer_prob(self, orig_prob: float, from_mkt: str, to_mkt: str) -> float:
        """
        Estimate probability increase when switching to a safer market.
        These are conservative heuristic boosts.
        """
        boosts = {
            ("home_win", "dc_12"):   0.12,
            ("home_win", "dc_1x"):   0.15,
            ("away_win", "dc_x2"):   0.15,
            ("draw",     "dc_1x"):   0.18,
            ("over_2.5", "over_1.5"): 0.15,
            ("over_1.5", "over_0.5"): 0.18,
            ("over_3.5", "over_2.5"): 0.18,
            ("btts_yes", "over_0.5"): 0.12,
        }
        boost = boosts.get((from_mkt, to_mkt), 0.10)
        return min(0.95, orig_prob + boost)

    def _adjust_odds(self, orig_odds: float, from_mkt: str, to_mkt: str) -> float:
        """Reduce odds when switching to a safer market."""
        reductions = {
            ("home_win", "dc_12"):    0.30,
            ("home_win", "dc_1x"):    0.35,
            ("away_win", "dc_x2"):    0.35,
            ("draw",     "dc_1x"):    0.35,
            ("over_2.5", "over_1.5"): 0.25,
            ("over_1.5", "over_0.5"): 0.30,
            ("over_3.5", "over_2.5"): 0.35,
            ("btts_yes", "over_0.5"): 0.20,
        }
        reduction = reductions.get((from_mkt, to_mkt), 0.20)
        new_odds = orig_odds * (1 - reduction)
        return round(max(1.10, new_odds), 2)
