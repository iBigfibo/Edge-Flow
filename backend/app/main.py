"""
EdgeFlow AI — Backend
FastAPI application entry point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.api.routes import (
    chat,
    research,
    ticket,
    converter,
    risk,
    ocr,
    markets,
    arb,
    tips,
    bookmakers,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create DB tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown cleanup (if any)


app = FastAPI(
    title="EdgeFlow AI",
    description="AI-powered sports & prediction market research assistant",
    version="1.0.0",
    lifespan=lifespan,
)

# ── Middleware ──────────────────────────────────────────────────────────────
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ─────────────────────────────────────────────────────────────────
app.include_router(chat.router,      prefix="/api/chat",      tags=["Chat"])
app.include_router(research.router,  prefix="/api/research",  tags=["Research"])
app.include_router(ticket.router,    prefix="/api/ticket",    tags=["Ticket"])
app.include_router(converter.router, prefix="/api/converter", tags=["Converter"])
app.include_router(risk.router,      prefix="/api/risk",      tags=["Risk"])
app.include_router(ocr.router,       prefix="/api/ocr",       tags=["OCR"])
app.include_router(markets.router,   prefix="/api/markets",   tags=["Markets"])
app.include_router(arb.router,         prefix="/api/arb",         tags=["Arbitrage"])
app.include_router(tips.router,        prefix="/api/tips",        tags=["Tips"])
app.include_router(bookmakers.router,  prefix="/api/bookmakers",  tags=["Bookmakers"])


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "EdgeFlow AI"}
