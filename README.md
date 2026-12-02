# Air-UP — The Daily Air Quality Action Agent

> **Don't Just Know Your Air. Act on It.**

Air-UP is a complete, AI-powered air quality intelligence platform that transforms complex environmental measurements into simple, personalized, and actionable daily recommendations. Built for a national-level innovation competition, it combines IBM Granite, IBM Cloud, real-time AQI data, multi-agent AI, and a modern React dashboard.

---

## Table of Contents

1. [Architecture Overview](#architecture)
2. [Technology Stack](#stack)
3. [Quick Start](#quickstart)
4. [Environment Configuration](#config)
5. [Backend API](#api)
6. [AI Agents](#agents)
7. [RAG Knowledge System](#rag)
8. [Frontend](#frontend)
9. [Testing](#testing)
10. [IBM Cloud Deployment](#deployment)
11. [Data Sources](#datasources)
12. [Security & Responsible AI](#security)

---

## Architecture Overview <a name="architecture"></a>

```
┌─────────────────────────────────────────────────────────────────┐
│                        React Frontend                           │
│         Dashboard · Map · Chat · Reports · Settings             │
└────────────────────────┬────────────────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────────────────┐
│                    FastAPI Backend                               │
│                   Agent Orchestrator                            │
│  ┌────────────┐ ┌──────────────┐ ┌───────────┐ ┌───────────┐  │
│  │ AQI Data   │ │   Health     │ │Forecasting│ │Community  │  │
│  │  Agent     │ │  Advisory    │ │  Agent    │ │  Action   │  │
│  │            │ │  Agent       │ │           │ │  Agent    │  │
│  └──────┬─────┘ └──────┬───────┘ └─────┬─────┘ └─────┬─────┘  │
│         └──────────────┴───────────────┴─────────────┘         │
│                              │                                  │
│                    IBM Granite (watsonx.ai)                     │
│                    RAG Pipeline (ChromaDB)                      │
└─────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
         OpenAQ/WAQI     Weather API        IBM Cloud
          CPCB/IQAir                         Services
```

### Four-Agent Workflow

1. **AQI Data Agent** → Retrieves current AQI from WAQI/IQAir/OpenAQ/CPCB, normalizes to NAQI standard, provides historical data
2. **Forecasting Agent** → Analyzes 48h history + weather → predicts next 24/48/72h using XGBoost or statistical models
3. **Health Advisory Agent** → Translates AQI into personalized recommendations by age group, health conditions, and activity level
4. **Community Action Agent** → Creates role-specific recommendations for citizens, schools, businesses, and policymakers

---

## Technology Stack <a name="stack"></a>

| Layer        | Technology |
|---|---|
| AI/LLM       | IBM Granite (ibm/granite-13b-instruct-v2) via watsonx.ai |
| RAG          | ChromaDB + sentence-transformers (all-MiniLM-L6-v2) |
| Cloud        | IBM Cloud Code Engine, IBM Cloud Object Storage |
| Backend      | Python 3.11, FastAPI, SQLAlchemy, Alembic |
| Frontend     | React 18, TypeScript, Tailwind CSS, Recharts |
| Database     | PostgreSQL (IBM Cloud Databases) / SQLite (dev) |
| Cache        | Redis |
| Forecasting  | XGBoost, scikit-learn, statistical time-series |
| Auth         | JWT (python-jose + passlib) |

---

## Quick Start <a name="quickstart"></a>

### Prerequisites
- Python 3.11+
- Node.js 20+
- Git

### 1. Clone and configure

```bash
git clone <repo-url>
cd air-up
cp .env.example .env
# Edit .env — at minimum, set USE_MOCK_DATA=true for demo mode
```

### 2. Start the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API will be live at http://localhost:8000
API documentation: http://localhost:8000/api/docs

### 3. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend will be live at http://localhost:3000

### 4. Open the demo

Navigate to http://localhost:3000/demo/dashboard — this bypasses authentication and uses simulated data.

> **Note:** With `USE_MOCK_DATA=true`, all AQI readings are simulated. Real data requires API keys configured in `.env`.

---

## Environment Configuration <a name="config"></a>

Copy `.env.example` to `.env` and configure:

| Variable | Description | Required for live data |
|---|---|---|
| `WATSONX_API_KEY` | IBM watsonx.ai API key | Yes (AI features) |
| `WATSONX_PROJECT_ID` | watsonx.ai project ID | Yes (AI features) |
| `WAQI_TOKEN` | World Air Quality Index API token | Recommended |
| `OPENAQ_API_KEY` | OpenAQ v3 API key | Recommended |
| `IQAIR_API_KEY` | IQAir AirVisual API key | Optional |
| `OPENWEATHER_API_KEY` | OpenWeatherMap API key | Recommended |
| `DATABASE_URL` | PostgreSQL connection string | For persistence |
| `USE_MOCK_DATA` | Set `false` to use live APIs | — |

**Free API keys:**
- WAQI: https://aqicn.org/data-platform/token/
- OpenAQ: https://docs.openaq.org/
- OpenWeatherMap: https://openweathermap.org/api
- IBM watsonx.ai trial: https://dataplatform.cloud.ibm.com/

---

## Backend API <a name="api"></a>

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/auth/register` | User registration |
| POST | `/api/auth/login` | JWT login |
| GET | `/api/auth/me` | Current user |
| GET | `/api/aqi/current` | Current AQI |
| GET | `/api/aqi/history` | AQI history (up to 168h) |
| GET | `/api/aqi/nearby` | Nearby stations by coordinates |
| GET | `/api/aqi/forecast` | 72h AQI forecast |
| GET | `/api/aqi/dashboard` | Full dashboard data (all agents) |
| GET | `/api/recommendations/daily` | Personalized daily recommendations |
| GET | `/api/recommendations/community` | Community recommendations |
| GET | `/api/alerts` | Active alerts for a city |
| POST | `/api/alerts/preferences` | Update alert preferences |
| POST | `/api/chat` | AI chat (IBM Granite + RAG) |
| GET | `/api/reports` | Generate air quality report |

---

## AI Agents <a name="agents"></a>

### Agent 1: AQI Data Agent (`app/agents/aqi_agent.py`)
- Fetches from WAQI → IQAir → OpenAQ in priority order
- Normalizes all readings to NAQI (Indian standard)
- Calculates AQI from raw pollutant values using official breakpoints
- Falls back to mock data when APIs are unavailable
- Tags each reading: `measured` / `calculated` / `estimated`

### Agent 2: Health Advisory Agent (`app/agents/health_agent.py`)
- Evidence-based recommendation tables for all 6 AQI categories
- Personalized by age group (child/teen/adult/senior)
- Additional recommendations for respiratory conditions, outdoor workers
- IBM Granite generates personalized natural-language summaries
- **Never diagnoses, prescribes, or guarantees protection**

### Agent 3: Forecasting Agent (`app/agents/forecasting_agent.py`)
- Statistical AR(1) mean-reversion model with weather adjustment
- XGBoost model when trained (call `train_model()` with historical data)
- 24h, 48h, 72h predictions with confidence intervals
- IBM Granite generates plain-language explanations
- **Always labeled as predictions, never as measurements**

### Agent 4: Community Action Agent (`app/agents/community_agent.py`)
- Recommendations for 5 stakeholder groups
- Awareness campaign suggestions by AQI category
- Known pollution hotspot identification (evidence-based, with disclaimer)
- Policy recommendations with source citations (WHO, CPCB, MoEFCC)

---

## RAG Knowledge System <a name="rag"></a>

The RAG pipeline (`app/rag/pipeline.py`) provides grounded, cited answers:

**Seed knowledge base includes:**
- WHO Global Air Quality Guidelines 2021
- CPCB National Ambient Air Quality Standards
- PM2.5 health effects research
- N95 respirator guidance (CDC)
- Air purifier guidance (EPA)
- India's National Clean Air Programme
- Vehicle emission standards (BS-VI)
- Indoor air pollution guidance (WHO)
- Children and air quality (WHO)
- Urban tree planting effectiveness

**Pipeline:**
1. User query → ChromaDB semantic search
2. Top K relevant chunks retrieved
3. Chunks + live AQI context + user profile → Granite prompt
4. Granite generates grounded answer with citations

---

## Frontend <a name="frontend"></a>

### Pages
| Page | Path | Description |
|---|---|---|
| Landing | `/` | Marketing page |
| Login | `/login` | Authentication |
| Onboarding | `/onboarding` | Profile setup |
| Dashboard | `/app/dashboard` | Main AQI dashboard |
| Map | `/app/map` | Monitoring station map |
| Daily Actions | `/app/recommendations` | Personalized action plan |
| Forecast | `/app/forecast` | 72h forecast + alerts |
| Community | `/app/community` | Community insights |
| AI Chat | `/app/chat` | IBM Granite chat |
| Reports | `/app/reports` | Downloadable reports |
| Settings | `/app/settings` | User preferences |

Demo mode (no login required): `/demo/dashboard`

---

## Testing <a name="testing"></a>

```bash
# Backend tests (pytest)
cd backend
pip install pytest pytest-asyncio
pytest ../tests/backend/ -v --tb=short

# Individual test classes
pytest ../tests/backend/test_agents.py::TestAQIDataAgent -v
pytest ../tests/backend/test_agents.py::TestOrchestrator -v
pytest ../tests/backend/test_agents.py::TestAPIEndpoints -v

# Frontend tests (Vitest)
cd frontend
npm test
```

The test suite covers:
- AQI data retrieval and normalization
- AQI category mapping
- NAQI calculation from pollutants
- All four agent outputs
- Agent orchestration workflow
- RAG pipeline with and without Granite
- FastAPI endpoint validation
- Authentication flow

---

## IBM Cloud Deployment <a name="deployment"></a>

### Prerequisites
- IBM Cloud CLI with Code Engine plugin
- IBM Container Registry access
- IBM Cloud Databases for PostgreSQL instance
- IBM watsonx.ai project

### Deploy

```bash
# Set environment variables
export IBM_CLOUD_API_KEY=your-api-key
export WATSONX_API_KEY=your-watsonx-key
export WATSONX_PROJECT_ID=your-project-id
export DATABASE_URL=postgresql://...

# Run deployment script
bash deployment/deploy.sh
```

### IBM Cloud Services Used
| Service | Purpose |
|---|---|
| IBM Code Engine | Application hosting (auto-scaling) |
| IBM watsonx.ai | IBM Granite LLM inference |
| IBM Cloud Databases (PostgreSQL) | Application database |
| IBM Cloud Object Storage | Reports, documents |
| IBM Cloud Secrets Manager | API key management |
| IBM Cloud Monitoring | Logging, metrics |

---

## Data Sources <a name="datasources"></a>

| Source | Data | URL |
|---|---|---|
| WAQI (World Air Quality Index) | Real-time AQI, 1000+ cities | https://aqicn.org |
| OpenAQ | Open source air quality | https://openaq.org |
| IQAir AirVisual | Real-time + forecast | https://www.iqair.com |
| CPCB India | Official Indian data | https://cpcb.nic.in |
| OpenWeatherMap | Weather + meteorological | https://openweathermap.org |

**Important:** When `USE_MOCK_DATA=true`, all readings are simulated and clearly labeled. The application never fabricates real-time data or presents estimates as measurements.

---

## Security & Responsible AI <a name="security"></a>

### Security
- JWT authentication with configurable expiry
- bcrypt password hashing
- CORS restriction to configured origins
- Security headers (X-Content-Type-Options, X-Frame-Options, CSP)
- No secrets in code or version control
- IBM Cloud Secrets Manager for production credentials

### Responsible AI Principles
1. **No invented data** — AQI values always sourced from real APIs or clearly labeled as simulated
2. **No medical diagnosis** — Recommendations are general guidance, not prescriptions
3. **No guaranteed protection** — Masks and purifiers described accurately with effectiveness caveats
4. **Source citation** — All policy recommendations reference original sources
5. **Uncertainty disclosure** — Forecasts always labeled as predictions with confidence ranges
6. **Data minimization** — Health conditions stored locally only, never sent to AI APIs
7. **Official guidelines** — All recommendations grounded in WHO and CPCB standards

---

## Project Structure

```
air-up/
├── frontend/              React + TypeScript + Tailwind
│   └── src/
│       ├── pages/         Dashboard, Map, Chat, etc.
│       ├── components/    AQICard, ChatWidget, CitySelector
│       ├── charts/        AQIGauge, TrendChart, ForecastChart
│       ├── services/      API client, utilities
│       └── context/       Zustand global store
├── backend/
│   └── app/
│       ├── agents/        4 AI agents
│       ├── orchestrator/  Multi-agent coordinator
│       ├── rag/           RAG pipeline + knowledge base
│       ├── api/           FastAPI routes
│       ├── models/        SQLAlchemy ORM models
│       ├── schemas/       Pydantic DTOs
│       ├── services/      IBM Granite service
│       └── core/          Config, settings
├── tests/                 Backend test suite
├── deployment/            Dockerfile, IBM Cloud scripts
├── data/                  Mock data, knowledge documents
├── .env.example           Environment template
├── Dockerfile             Multi-stage build
└── README.md              This file
```

---

## Credits

Built with:
- **IBM Bob** — AI development environment
- **IBM Granite** — Primary foundation model (ibm/granite-13b-instruct-v2)
- **IBM watsonx.ai** — Model inference platform
- **IBM Cloud** — Infrastructure and managed services

Data standards and guidelines from:
- World Health Organization (WHO)
- Central Pollution Control Board (CPCB), India
- Ministry of Environment, Forest and Climate Change (MoEFCC), India
- United States EPA

---

*Air-UP © 2026 · Built for the IBM Cloud Innovation Challenge*
