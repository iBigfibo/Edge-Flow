# EdgeFlow AI — Deployment & Scaling Guide

## 1. Quick Start (Local Development)

### Prerequisites
- Docker & Docker Compose
- Node.js 20+
- Python 3.11+

### Steps

```bash
# 1. Clone and configure
cd edgeflow-ai
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env.local

# 2. Fill in your API keys
# backend/.env:
#   ANTHROPIC_API_KEY=sk-ant-...
#   API_FOOTBALL_KEY=...  (from api-sports.io)
#   POLYMARKET_API_KEY=...
#   KALSHI_API_KEY=...
#
# frontend/.env.local:
#   NEXT_PUBLIC_ANTHROPIC_API_KEY=sk-ant-...

# 3. Start all services
docker-compose up --build

# Services:
#   Frontend  → http://localhost:3000
#   Backend   → http://localhost:8000
#   API Docs  → http://localhost:8000/docs
#   Postgres  → localhost:5432
#   Redis     → localhost:6379
```

---

## 2. API Keys Setup

### Anthropic (Required for AI)
1. Visit https://console.anthropic.com
2. Create API key
3. Set `ANTHROPIC_API_KEY` in backend and `NEXT_PUBLIC_ANTHROPIC_API_KEY` in frontend

### API-Football (Sports Data)
1. Visit https://www.api-football.com
2. Free tier: 100 requests/day
3. Set `API_FOOTBALL_KEY`

### Polymarket
1. Visit https://docs.polymarket.com
2. CLOB API is public (no key needed for read operations)
3. For trading: create account and get API key

### Kalshi
1. Visit https://trading-api.kalshi.com/trade-api/v2/
2. Create account at https://kalshi.com
3. Generate API key from account settings

---

## 3. Production Deployment

### Railway (Recommended for MVP)
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up

# Set environment variables
railway variables set ANTHROPIC_API_KEY=sk-ant-...
railway variables set DATABASE_URL=...
```

### Vercel (Frontend only)
```bash
cd frontend
npm install -g vercel
vercel --prod

# Add env vars in Vercel dashboard:
# NEXT_PUBLIC_ANTHROPIC_API_KEY
# NEXT_PUBLIC_API_URL (your backend URL)
```

### AWS / GCP / DigitalOcean (Full stack)
```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Push to container registry
docker tag edgeflow-backend gcr.io/your-project/edgeflow-backend
docker push gcr.io/your-project/edgeflow-backend

# Deploy with Kubernetes or Cloud Run
```

---

## 4. Database Setup

```bash
# Run migrations
cd backend
pip install -r requirements.txt
alembic upgrade head

# Or with Docker
docker-compose exec backend alembic upgrade head
```

---

## 5. Scaling Architecture (Global AI Trading Platform)

### Phase 1 — MVP (Current)
```
User → Vercel (Next.js) → Railway (FastAPI) → PostgreSQL
                                           → Redis cache
                                           → Anthropic API
                                           → Sports APIs
```

### Phase 2 — Growth (10K users)
```
CDN (Cloudflare)
    ↓
Load Balancer (AWS ALB)
    ↓
K8s Cluster
  ├── Frontend pods (3x)
  ├── API pods (5x)
  ├── Worker pods (3x) — async workflow processing
  └── ML pods (2x) — custom probability model
    ↓
┌─────────────────────────────────────────┐
│ PostgreSQL RDS (multi-AZ)               │
│ Redis Cluster (ElastiCache)             │
│ S3 (screenshot storage)                 │
│ SQS (async job queue)                   │
└─────────────────────────────────────────┘
```

### Phase 3 — Scale (100K+ users)
- Replace mock data with real sports data pipeline (Apache Kafka)
- Custom ML probability model (LightGBM/XGBoost) trained on historical data
- WebSocket streaming for live odds updates
- On-chain prediction market execution (Web3 integration)
- Multi-region deployment (US, EU, Asia)
- User accounts, saved tickets, portfolio tracking

---

## 6. Key Enhancements Roadmap

### AI Model Improvements
- Train custom probability model on 10+ years of football data
- Incorporate live odds movements (market intelligence)
- Add NLP for news sentiment analysis
- Real-time injury/lineup data integration

### Prediction Market Enhancements
- Direct on-chain execution via Polymarket CLOB API
- Kalshi API trading integration
- Portfolio P&L tracking
- Automated position management (stop-loss, take-profit)

### Sports Betting Features
- Live in-play betting research
- Asian handicap markets
- Player prop markets
- Arbitrage detection across bookmakers

### Platform Features
- User authentication (NextAuth.js)
- Saved ticket history
- Performance analytics dashboard
- Telegram/Discord bot integration
- Mobile app (React Native)

### Data Pipeline
- Real-time odds scraping (Puppeteer cluster)
- Historical results database (5+ years)
- API rate limit management with circuit breakers
- Data quality monitoring

---

## 7. Environment Variables Reference

```env
# Backend
ANTHROPIC_API_KEY=          # Claude API key
API_FOOTBALL_KEY=           # api-sports.io key
THE_ODDS_API_KEY=           # theoddsapi.com (alternative)
POLYMARKET_API_KEY=         # Polymarket CLOB key
KALSHI_API_KEY=             # Kalshi API key
DATABASE_URL=               # PostgreSQL connection string
REDIS_URL=                  # Redis connection string
DEBUG=false                 # Enable debug logging
MIN_EDGE_THRESHOLD=0.05     # Minimum edge to flag (5%)
HIGH_RISK_ODDS_THRESHOLD=3.0 # Odds above this = high risk

# Frontend
NEXT_PUBLIC_ANTHROPIC_API_KEY=  # Claude API key (browser)
NEXT_PUBLIC_API_URL=            # Backend API URL
```

---

## 8. Testing

```bash
# Backend tests
cd backend
pytest tests/ -v

# Frontend
cd frontend
npm run lint
npm run build
```

---

## 9. Monitoring (Production)

- **Sentry** — Error tracking
- **DataDog** — API performance metrics
- **Grafana** — Sports data pipeline monitoring
- **Uptime Robot** — Service availability

---

## 10. Security Checklist

- [ ] Rotate API keys before production
- [ ] Enable rate limiting on all endpoints
- [ ] Add authentication middleware
- [ ] Encrypt database at rest
- [ ] Enable HTTPS only
- [ ] Add CORS restrictions for production domain
- [ ] Sanitize all user inputs
- [ ] Implement request logging for audit trail
