"""EdgeFlow AI — Bookmakers Registry Routes"""
from fastapi import APIRouter
from typing import Optional
from app.data.bookmakers import (
    BOOKMAKERS, get_by_region, get_by_tier,
    get_sharp_books, get_crypto_books, get_display_list,
    TOTAL_BOOKMAKERS, REGIONS_COVERED, TIER_1_COUNT, CRYPTO_COUNT,
)

router = APIRouter()

@router.get("/")
async def list_bookmakers(region: Optional[str] = None, tier_max: int = 3, crypto_only: bool = False):
    """List all bookmakers, optionally filtered by region and tier."""
    books = get_display_list(region=region, tier_max=tier_max)
    if crypto_only:
        books = [b for b in books if b.get("crypto")]
    return {
        "total": len(books),
        "bookmakers": books,
        "registry_size": TOTAL_BOOKMAKERS,
        "regions": REGIONS_COVERED,
    }

@router.get("/stats")
async def bookmaker_stats():
    """Registry statistics."""
    return {
        "total_bookmakers": TOTAL_BOOKMAKERS,
        "tier_1": TIER_1_COUNT,
        "crypto_accepting": CRYPTO_COUNT,
        "regions_covered": REGIONS_COVERED,
        "breakdown_by_tier": {
            1: sum(1 for v in BOOKMAKERS.values() if v["tier"] == 1),
            2: sum(1 for v in BOOKMAKERS.values() if v["tier"] == 2),
            3: sum(1 for v in BOOKMAKERS.values() if v["tier"] == 3),
        },
    }

@router.get("/sharp")
async def sharp_books():
    """Return the sharpest bookmakers (best reference lines for arb)."""
    books = get_sharp_books()
    return {"books": list(books.values()), "count": len(books)}

@router.get("/{region}")
async def bookmakers_by_region(region: str):
    """Return bookmakers for a specific region (uk, us, ng, au, etc.)"""
    books = get_by_region(region)
    return {
        "region": region,
        "count": len(books),
        "bookmakers": sorted(books.values(), key=lambda x: (x["tier"], x["margin_pct"])),
    }
