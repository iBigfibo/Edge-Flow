"""
EdgeFlow AI — OCR Screenshot Parser
Extracts betting slips, booking codes, and market data from images.
"""

import re
import io
import base64
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image
import pytesseract
import cv2
import numpy as np

from app.schemas.models import Platform, Selection
from app.modules.converter.converter import MARKET_CANONICAL_MAP, PLATFORM_MARKET_LABELS


# ── OCR Config ────────────────────────────────────────────────────────────────

TESSERACT_CONFIG = "--oem 3 --psm 6"  # Uniform block of text

# Odds patterns: decimal (1.85), fractional (5/4), American (+185 / -110)
ODDS_PATTERN    = re.compile(r"\b(\d+\.\d{1,2})\b|\b(\d+/\d+)\b|\b([+-]\d{2,4})\b")
DATE_PATTERN    = re.compile(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b")
TIME_PATTERN    = re.compile(r"\b(\d{1,2}:\d{2}(?:\s?[AP]M)?)\b", re.IGNORECASE)
BOOKING_PATTERN = re.compile(r"\b([A-Z0-9]{6,12})\b")  # Booking code-like strings

# Platform detection keywords
PLATFORM_SIGNATURES = {
    Platform.BET365:     ["bet365", "bet 365"],
    Platform.PINNACLE:   ["pinnacle"],
    Platform.DRAFTKINGS: ["draftkings", "draft kings"],
    Platform.FANDUEL:    ["fanduel", "fan duel"],
    Platform.STAKE:      ["stake.com", "stake"],
    Platform.ONEXBET:    ["1xbet", "1x bet"],
    Platform.POLYMARKET: ["polymarket", "poly market"],
    Platform.KALSHI:     ["kalshi"],
}

# Common market name aliases for detection in OCR text
MARKET_ALIASES = {
    **{k: v for k, v in MARKET_CANONICAL_MAP.items()},
    "match result": "home_win",   # Generic
    "full time result": "home_win",
    "goals": "over_2.5",
    "score": "btts_yes",
}


class OCRParser:
    """
    Processes uploaded images:
    1. Preprocesses image (grayscale, denoise, threshold)
    2. Runs Tesseract OCR
    3. Parses text into structured ticket data
    """

    def parse_image(self, image_bytes: bytes) -> Dict:
        """Main entry: bytes → structured ticket."""
        # Preprocess
        processed = self._preprocess(image_bytes)

        # Extract text
        raw_text = pytesseract.image_to_string(processed, config=TESSERACT_CONFIG)

        # Detect platform
        platform = self._detect_platform(raw_text)

        # Extract structured data
        events      = self._extract_events(raw_text)
        odds_list   = self._extract_odds(raw_text)
        booking     = self._extract_booking_code(raw_text)
        markets     = self._extract_markets(raw_text)
        dates       = self._extract_dates(raw_text)
        total_odds  = self._extract_total_odds(raw_text)
        stake       = self._extract_stake(raw_text)

        # Build selections
        selections = self._build_selections(events, markets, odds_list, platform)

        # Confidence based on what we found
        confidence = self._compute_confidence(selections, platform, booking)

        return {
            "raw_text": raw_text,
            "platform_detected": platform.value if platform else None,
            "booking_code": booking,
            "total_odds": total_odds,
            "stake": stake,
            "dates_found": dates,
            "extracted_ticket": {
                "platform": platform.value if platform else "unknown",
                "selections": selections,
                "booking_code": booking,
                "total_odds": total_odds,
                "stake": stake,
            } if selections else None,
            "extracted_markets": selections,
            "confidence": confidence,
        }

    # ── Image preprocessing ───────────────────────────────────────────────────

    def _preprocess(self, image_bytes: bytes) -> Image.Image:
        """Enhance image for better OCR accuracy."""
        # Load image
        np_arr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if img is None:
            # Fallback: try PIL directly
            pil_img = Image.open(io.BytesIO(image_bytes)).convert("L")
            return pil_img

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Scale up for better OCR (2x)
        scale = 2
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

        # Denoise
        gray = cv2.fastNlMeansDenoising(gray, h=10)

        # Adaptive threshold
        thresh = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )

        return Image.fromarray(thresh)

    # ── Text extraction helpers ───────────────────────────────────────────────

    def _detect_platform(self, text: str) -> Optional[Platform]:
        text_lower = text.lower()
        for platform, sigs in PLATFORM_SIGNATURES.items():
            if any(sig in text_lower for sig in sigs):
                return platform
        return None

    def _extract_events(self, text: str) -> List[str]:
        """
        Extract match names: look for 'Team A vs Team B' or 'Team A v Team B'.
        """
        vs_pattern = re.compile(
            r"([A-Z][a-zA-Z\s\.]{2,25})\s+(?:vs?\.?|V\.?)\s+([A-Z][a-zA-Z\s\.]{2,25})",
            re.IGNORECASE
        )
        matches = vs_pattern.findall(text)
        return [f"{h.strip()} vs {a.strip()}" for h, a in matches]

    def _extract_odds(self, text: str) -> List[float]:
        """Extract all decimal odds values from text."""
        decimal = re.findall(r"\b(\d+\.\d{1,2})\b", text)
        # Filter to realistic odds range: 1.01 - 100.0
        return [float(o) for o in decimal if 1.01 <= float(o) <= 100.0]

    def _extract_booking_code(self, text: str) -> Optional[str]:
        """Look for booking code patterns (alphanumeric 6-12 chars)."""
        # Common prefix: "Code:", "Booking:", "Ref:"
        code_pattern = re.compile(
            r"(?:code|booking|ref|ticket|id)[:\s#]+([A-Z0-9]{5,14})",
            re.IGNORECASE
        )
        match = code_pattern.search(text)
        if match:
            return match.group(1)
        # Fallback: look for isolated uppercase codes
        codes = BOOKING_PATTERN.findall(text)
        # Filter out common false positives
        filtered = [c for c in codes if not any(w in c.lower() for w in ["the", "and", "for"])]
        return filtered[0] if filtered else None

    def _extract_markets(self, text: str) -> List[str]:
        """Find market names in OCR text."""
        found = []
        text_lower = text.lower()
        for alias, canonical in MARKET_ALIASES.items():
            if alias in text_lower:
                found.append(canonical)
        return list(dict.fromkeys(found))  # Deduplicate, preserve order

    def _extract_dates(self, text: str) -> List[str]:
        return DATE_PATTERN.findall(text)

    def _extract_total_odds(self, text: str) -> Optional[float]:
        """Find 'Total Odds: X.XX' or similar."""
        pattern = re.compile(r"(?:total|combined|accum)[^\d]*(\d+\.\d{2})", re.IGNORECASE)
        match = pattern.search(text)
        if match:
            return float(match.group(1))
        return None

    def _extract_stake(self, text: str) -> Optional[float]:
        """Find stake amount."""
        pattern = re.compile(r"(?:stake|wager|bet)[^\d£$€]*([£$€]?\d+(?:\.\d{2})?)", re.IGNORECASE)
        match = pattern.search(text)
        if match:
            amt = re.sub(r"[£$€]", "", match.group(1))
            try:
                return float(amt)
            except ValueError:
                pass
        return None

    def _build_selections(
        self,
        events: List[str],
        markets: List[str],
        odds_list: List[float],
        platform: Optional[Platform],
    ) -> List[Dict]:
        """Zip events, markets, and odds into selection objects."""
        selections = []
        labels = PLATFORM_MARKET_LABELS.get(platform, {}) if platform else {}

        for i, event in enumerate(events):
            parts = re.split(r"\s+vs?\s+", event, flags=re.IGNORECASE)
            home = parts[0].strip() if len(parts) > 0 else "Home"
            away = parts[1].strip() if len(parts) > 1 else "Away"

            canonical_market = markets[i] if i < len(markets) else "home_win"
            display_market = labels.get(canonical_market, canonical_market.replace("_", " ").title())

            # Use matched odds or fallback
            odds = odds_list[i] if i < len(odds_list) else 2.0

            selections.append({
                "event": event,
                "home_team": home,
                "away_team": away,
                "market": display_market,
                "odds": odds,
                "probability": round(1.0 / odds, 3) if odds > 1 else 0.5,
                "risk_level": "medium",
            })

        return selections

    def _compute_confidence(
        self,
        selections: List[Dict],
        platform: Optional[Platform],
        booking: Optional[str],
    ) -> float:
        score = 0.0
        if selections:
            score += 0.5
        if platform:
            score += 0.25
        if booking:
            score += 0.15
        if selections and all(s.get("odds", 0) > 1 for s in selections):
            score += 0.10
        return round(min(1.0, score), 2)
