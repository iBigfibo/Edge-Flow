# GitHub → Vercel Deployment Guide
# EdgeFlow AI — Step by Step

---

## OVERVIEW

The frontend (Next.js) deploys to Vercel for free.
The backend (FastAPI) deploys to Railway for free.
Both connect via environment variables.

```
GitHub repo
  ├── frontend/   → Vercel (auto-deploys on push)
  └── backend/    → Railway (auto-deploys on push)
```

---

## STEP 1 — Create GitHub Repository

### Option A: GitHub website (easiest)

1. Go to https://github.com/new
2. Repository name: `edgeflow-ai`
3. Set to **Private** (recommended — contains your app code)
4. Click **Create repository**
5. GitHub will show you commands — follow Step 2 below

### Option B: GitHub CLI
```bash
gh repo create edgeflow-ai --private --source=. --push
```

---

## STEP 2 — Push Code to GitHub

Open your terminal in the `edgeflow-ai` folder:

```bash
# Navigate to your project
cd edgeflow-ai

# Initialize git (if not already done)
git init

# Add all files
git add .

# First commit
git commit -m "feat: EdgeFlow AI MVP — sports arb, tips, prediction markets"

# Connect to your GitHub repo (replace YOUR_USERNAME)
git remote add origin https://github.com/YOUR_USERNAME/edgeflow-ai.git

# Push
git push -u origin main
```

**Check it worked:** Go to https://github.com/YOUR_USERNAME/edgeflow-ai
You should see all your files there.

---

## STEP 3 — Deploy Frontend to Vercel

### 3a. Sign up / log in
Go to https://vercel.com and sign in with GitHub.

### 3b. Import your repository
1. Click **"Add New Project"**
2. Find `edgeflow-ai` in your repo list
3. Click **Import**

### 3c. Configure the deployment
On the configuration screen:

| Setting | Value |
|---------|-------|
| **Framework Preset** | Next.js (auto-detected) |
| **Root Directory** | `frontend` ← IMPORTANT |
| **Build Command** | `npm run build` |
| **Output Directory** | `.next` |
| **Install Command** | `npm install` |

### 3d. Add environment variables
Still on the same screen, scroll to **Environment Variables** and add:

```
NEXT_PUBLIC_ANTHROPIC_API_KEY = sk-ant-api03-your-key-here
NEXT_PUBLIC_API_URL = https://your-backend.railway.app
```

(You'll get the Railway URL in Step 4 — for now you can add it after)

### 3e. Deploy
Click **Deploy**. Vercel builds and deploys automatically.
Your site will be live at: `https://edgeflow-ai.vercel.app`

---

## STEP 4 — Deploy Backend to Railway

Railway is the easiest free Python hosting.

### 4a. Sign up
Go to https://railway.app and sign in with GitHub.

### 4b. Create new project
1. Click **"New Project"**
2. Select **"Deploy from GitHub repo"**
3. Choose `edgeflow-ai`
4. When asked what to deploy, select the **`backend`** folder

### 4c. Configure the service
Railway auto-detects Python. Set these in the service settings:

**Start command:**
```
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

**Root directory:** `backend`

### 4d. Add environment variables
In Railway dashboard → your service → **Variables** tab:

```
ANTHROPIC_API_KEY       = sk-ant-api03-your-key-here
THE_ODDS_API_KEY        = your-the-odds-api-key
API_FOOTBALL_KEY        = your-api-football-key
KALSHI_API_KEY          = your-kalshi-key
DATABASE_URL            = (Railway gives you this — see 4e)
REDIS_URL               = (Railway gives you this — see 4e)
DEBUG                   = false
MIN_EDGE_THRESHOLD      = 0.05
```

### 4e. Add PostgreSQL and Redis
In Railway dashboard:
1. Click **"+ New"** → **"Database"** → **"PostgreSQL"**
2. Click **"+ New"** → **"Database"** → **"Redis"**
3. Railway automatically sets `DATABASE_URL` and `REDIS_URL` variables

### 4f. Get your backend URL
Go to your backend service → **Settings** → **Domains**
Generate a domain. It'll look like: `edgeflow-backend.railway.app`

### 4g. Update Vercel with the backend URL
Go to Vercel → your project → **Settings** → **Environment Variables**
Update `NEXT_PUBLIC_API_URL` to `https://edgeflow-backend.railway.app`

---

## STEP 5 — Get Your API Keys

### Anthropic (Claude AI) — Required
1. https://console.anthropic.com
2. Go to **API Keys**
3. Click **Create Key**
4. Copy `sk-ant-api03-...` — add to both Vercel AND Railway

### The Odds API — For live arb scanning
1. https://the-odds-api.com
2. **Free tier: 500 requests/month** (enough for testing)
3. Sign up → copy API key

### API-Football — For live sports data
1. https://api-sports.io
2. **Free tier: 100 requests/day**
3. Sign up → go to **Dashboard** → copy API key

### Kalshi — For prediction market data
1. https://kalshi.com
2. Create account → **Settings** → **API** → Generate key

### Polymarket — No key needed
Public CLOB API, free to read.

---

## STEP 6 — Verify Everything Works

```bash
# Test your backend API
curl https://edgeflow-backend.railway.app/health
# Should return: {"status":"ok","service":"EdgeFlow AI"}

# Test arb endpoint
curl https://edgeflow-backend.railway.app/api/arb/sports/quick

# Test tips endpoint  
curl https://edgeflow-backend.railway.app/api/tips/daily
```

Open your Vercel URL in a browser and try:
- "Give me today's tips"
- "Find arbitrage in today's football"

---

## STEP 7 — Automatic Deployments (set and forget)

Once connected, every time you push to GitHub:
- **Vercel** auto-rebuilds and redeploys the frontend in ~60 seconds
- **Railway** auto-rebuilds and redeploys the backend in ~2 minutes

```bash
# Make a change, push it, and it goes live automatically
git add .
git commit -m "fix: improve arb scanner threshold"
git push
```

---

## TROUBLESHOOTING

### "Module not found" error on Vercel
Make sure **Root Directory** is set to `frontend` in Vercel settings.

### Backend returns 500 errors
Check Railway logs: Dashboard → service → **Logs** tab.
Usually means a missing environment variable.

### Arb scanner returns no results
The Odds API free tier has limited request quota. Check your usage at:
https://the-odds-api.com/account/

### CORS errors in browser
The backend already has CORS configured. Make sure `NEXT_PUBLIC_API_URL`
in Vercel matches your exact Railway URL (including https://).

### Build fails on Vercel — TypeScript errors
Run `npm run build` locally first to catch errors before pushing:
```bash
cd frontend
npm install
npm run build
```

---

## FREE TIER LIMITS

| Service | Free Tier | Upgrade When |
|---------|-----------|--------------|
| Vercel | 100GB bandwidth/mo, unlimited deploys | >100k users |
| Railway | $5 credit/mo (~500 hours) | Need always-on backend |
| Anthropic | Pay per token (~$0.003/1k tokens) | From day 1 |
| The Odds API | 500 requests/month | Scanning multiple sports |
| API-Football | 100 requests/day | Real-time research |

**For beta launch, Vercel + Railway free tiers will comfortably handle
your first 500-1000 users.**

---

## CUSTOM DOMAIN (Optional)

1. Buy a domain (Namecheap, Cloudflare, etc.)
2. In Vercel → project → **Settings** → **Domains**
3. Add your domain → follow DNS instructions
4. Done — SSL is automatic

---

## QUICK REFERENCE

```
Frontend (Vercel):  https://edgeflow-ai.vercel.app
Backend (Railway):  https://edgeflow-backend.railway.app
API Docs:           https://edgeflow-backend.railway.app/docs
GitHub:             https://github.com/YOUR_USERNAME/edgeflow-ai
```
