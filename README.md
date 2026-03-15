# EdgeFlow AI — MVP

> AI-powered sports & prediction market research assistant

---

## Architecture Overview

```
User Chat Interface (Next.js)
         ↓
   AI Command Parser (LLM)
         ↓
   Workflow Engine (FastAPI)
         ↓
┌────────────────────────────────────────────────┐
│  Sports Research  │  Prediction Market Analyzer│
│  Ticket Builder   │  Cross-Platform Converter  │
│  Risk Adjuster    │  OCR Parser                │
│  Booking Generator│                            │
└────────────────────────────────────────────────┘
         ↓
   PostgreSQL + Redis Cache
```

---

## Tech Stack

| Layer       | Technology               |
|-------------|--------------------------|
| Frontend    | Next.js 14, Tailwind CSS |
| Backend     | Python 3.11, FastAPI     |
| AI Layer    | Claude claude-sonnet-4-20250514 (Anthropic) |
| Sports Data | API-Football / TheSportsDB |
| Pred Markets| Polymarket / Kalshi APIs |
| OCR         | Tesseract + pytesseract  |
| Database    | PostgreSQL + SQLAlchemy  |
| Cache       | Redis                    |
| Deploy      | Docker Compose           |

---

## Quick Start

```bash
# Clone and enter
cd edgeflow-ai

# Start all services
docker-compose up --build

# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

---

## Environment Variables

```env
# Backend (.env)
ANTHROPIC_API_KEY=your_key
API_FOOTBALL_KEY=your_key
POLYMARKET_API_KEY=your_key
KALSHI_API_KEY=your_key
DATABASE_URL=postgresql://user:pass@localhost/edgeflow
REDIS_URL=redis://localhost:6379

# Frontend (.env.local)
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_ANTHROPIC_API_KEY=your_key
```

---

## Module Reference

### 1. Sports Research Engine
Fetches fixtures, team stats, H2H records, form guides.
Produces AI probability estimates vs market odds.

### 2. Prediction Market Analyzer
Connects to Polymarket/Kalshi APIs.
Compares market probability vs AI model probability.
Flags mispriced markets (edge > threshold).

### 3. Ticket Builder
Takes a list of selections and formats them per sportsbook.
Supports accumulators, singles, systems.

### 4. Cross-Platform Converter
Maps market names between platforms.
Normalizes odds formats (decimal, fractional, American).

### 5. Risk Adjustment Engine
Scores each selection's risk.
Substitutes high-risk markets with safer equivalents.

### 6. OCR Screenshot Parser
Accepts PNG/JPG/PDF uploads.
Extracts betting slip text, parses into structured ticket data.

### 7. Booking Code Generator
Formats structured ticket data into platform-specific booking codes.
For prediction markets: generates position summaries with stake suggestions.

### 8. AI Workflow Engine
Interprets natural language → dispatches to correct modules → returns structured response.
