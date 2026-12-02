# Air-UP – Technical Architecture Documentation

## System Architecture

### Component Overview

```
┌────────────────────────────────────────────────────────────────────┐
│                      Client (Browser)                              │
│   React 18 + TypeScript + Tailwind CSS + Recharts                  │
│   Pages: Dashboard · Map · Chat · Recommendations · Community      │
└───────────────────────────────┬────────────────────────────────────┘
                                │ HTTPS / REST API
                                │
┌───────────────────────────────▼────────────────────────────────────┐
│                   FastAPI Application (Python 3.11)                │
│                                                                    │
│  ┌─────────────────────────────────────────────────────────────┐  │
│  │                    Agent Orchestrator                       │  │
│  │  Coordinates all agents; structured JSON data exchange      │  │
│  └──────┬──────────┬──────────────┬────────────────┬──────────┘  │
│         │          │              │                │               │
│  ┌──────▼──────┐  ┌▼──────────┐  ┌▼─────────────┐ ┌▼──────────┐ │
│  │  AQI Data   │  │  Health   │  │ Forecasting  │ │Community  │ │
│  │  Agent      │  │ Advisory  │  │   Agent      │ │  Action   │ │
│  │             │  │  Agent    │  │              │ │  Agent    │ │
│  └──────┬──────┘  └─────┬─────┘  └──────┬───────┘ └─────┬─────┘ │
│         │               │               │               │         │
│  ┌──────▼───────────────▼───────────────▼───────────────▼──────┐  │
│  │                   IBM Granite (watsonx.ai)                   │  │
│  │        ibm/granite-13b-instruct-v2  via REST API            │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                    │
│  ┌────────────────────────────────────────────────────────────┐   │
│  │            RAG Pipeline (ChromaDB + Embeddings)            │   │
│  │  WHO guidelines · CPCB standards · Health research         │   │
│  └────────────────────────────────────────────────────────────┘   │
│                                                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────────────┐  │
│  │  SQLAlchemy │  │    Redis    │  │   JWT Auth + bcrypt       │  │
│  │  Async ORM  │  │    Cache    │  │   (python-jose + passlib) │  │
│  └──────┬──────┘  └─────────────┘  └──────────────────────────┘  │
└─────────┼──────────────────────────────────────────────────────────┘
          │
┌─────────▼──────────────────────────────────────────────────────────┐
│                        IBM Cloud Services                           │
│                                                                    │
│  ┌─────────────────┐  ┌──────────────────┐  ┌───────────────────┐ │
│  │   Databases for  │  │  Object Storage  │  │  Secrets Manager  │ │
│  │   PostgreSQL     │  │  (documents,     │  │  (API keys)       │ │
│  │                  │  │   reports)       │  │                   │ │
│  └─────────────────┘  └──────────────────┘  └───────────────────┘ │
│                                                                    │
│  ┌─────────────────┐  ┌──────────────────┐  ┌───────────────────┐ │
│  │   Code Engine   │  │   watsonx.ai     │  │   Monitoring +    │ │
│  │  (auto-scaling) │  │   (Granite LLM)  │  │   Logging         │ │
│  └─────────────────┘  └──────────────────┘  └───────────────────┘ │
└────────────────────────────────────────────────────────────────────┘
          │
┌─────────▼──────────────────────────────────────────────────────────┐
│                       External Data Sources                         │
│                                                                    │
│  WAQI (aqicn.org) · OpenAQ (v3) · IQAir AirVisual                 │
│  CPCB India · OpenWeatherMap · Satellite APIs                      │
└────────────────────────────────────────────────────────────────────┘
```

---

## Agent Data Flow

### 1. Dashboard Request Flow

```
User opens dashboard
        │
        ▼
Orchestrator.get_dashboard_data(city, user_profile)
        │
        ├─── [parallel] ──────────────────────────────────────────────┐
        │                                                              │
        ▼                                                              │
AQI Data Agent                                                         │
  → Try WAQI API                                                       │
  → Try IQAir API (fallback)                                          │
  → Try OpenAQ API (fallback)                                         │
  → Return mock data (if all fail or mock mode)                       │
  → Output: AQICurrentResponse + AQIHistoryResponse                   │
        │                                                              │
        ▼ (uses AQI output)                                            │
 ┌──────────────────────────────────────────────────┐                 │
 │            [parallel execution]                   │                 │
 │  ┌──────────────┐  ┌─────────────┐  ┌──────────┐│                 │
 │  │  Forecasting  │  │   Health   │  │Community ││                 │
 │  │    Agent      │  │  Advisory  │  │  Action  ││                 │
 │  │               │  │   Agent    │  │  Agent   ││                 │
 │  └───────┬───────┘  └─────┬──────┘  └────┬─────┘│                 │
 └──────────┼────────────────┼──────────────┼──────┘                 │
            │                │              │                         │
            ▼                ▼              ▼                         │
     ForecastResponse  DailyRecs  CommunityRecs                       │
            │                │              │                         │
            └────────────────┴──────────────┘                         │
                             │                                        │
                             ▼                                        │
                     Consolidated Dashboard JSON ◄────────────────────┘
                             │
                             ▼
                       React Frontend
```

### 2. Chat Request Flow

```
User sends message
        │
        ▼
Orchestrator.chat(message, city, user_profile)
        │
        ├─── Fetch live AQI context (if city provided)
        │
        ▼
RAG Pipeline.retrieve(query, n=4)
  → ChromaDB semantic search (or keyword fallback)
  → Returns top-K relevant knowledge chunks
        │
        ▼
GraniteService.build_rag_prompt(
  question, context_chunks, aqi_context, user_profile
)
        │
        ▼
IBM watsonx.ai → granite-13b-instruct-v2
        │
        ▼
ChatResponse with answer + citations
```

---

## Agent Input/Output Schemas

### Agent 1: AQI Data Agent

**Input:**
```python
city: str
lat: Optional[float]
lon: Optional[float]
hours: int  # for history
```

**Output (AQICurrentResponse):**
```json
{
  "aqi_value": 187.0,
  "aqi_category": "Moderate",
  "aqi_standard": "NAQI",
  "city": "Delhi",
  "pollutants": {"pm25": 95.4, "pm10": 142.3, "no2": 48.2, ...},
  "measurement_type": "measured|calculated|estimated",
  "timestamp": "2026-12-02T17:00:00Z",
  "data_age_minutes": 15.0,
  "is_fresh": true,
  "source": "waqi",
  "disclaimer": "..."
}
```

### Agent 2: Health Advisory Agent

**Input:**
```python
city: str
aqi_value: float
aqi_category: str
age_group: str  # child|teen|adult|senior
health_conditions: List[str]
outdoor_frequency: str  # never|sometimes|daily
```

**Output (DailyRecommendationsResponse):**
```json
{
  "summary": "Air quality in Delhi is at a moderate level...",
  "actions": [
    {"time_of_day": "morning", "action": "...", "priority": "medium"},
    ...
  ],
  "outdoor_safe": false,
  "wear_mask": false,
  "disclaimer": "These recommendations are general guidance, not medical advice."
}
```

### Agent 3: Forecasting Agent

**Input:**
```python
city: str
current_aqi: float
history: List[Dict]  # [{aqi, ts}, ...]
weather: Optional[Dict]
horizon_hours: int  # 72
```

**Output (ForecastResponse):**
```json
{
  "forecast_points": [
    {
      "horizon_hours": 24,
      "predicted_aqi": 215.0,
      "predicted_category": "Poor",
      "confidence_low": 180.0,
      "confidence_high": 250.0,
      "key_factors": ["Low wind speed (5 km/h) trapping pollutants"],
      "explanation": "In 24 hours, AQI is predicted to be 215 (Poor)..."
    }
  ],
  "overall_trend": "deteriorating",
  "disclaimer": "Forecasts are predictions, not measurements."
}
```

### Agent 4: Community Action Agent

**Input:**
```python
city: str
aqi_value: float
aqi_category: str
pollutants: Optional[Dict]
```

**Output (CommunityRecommendationsResponse):**
```json
{
  "recommendations_by_role": {
    "citizens": [...],
    "schools": [...],
    "businesses": [...],
    "municipal": [...],
    "policymakers": [...]
  },
  "awareness_campaigns": [...],
  "hotspots": [{"name": "...", "note": "..."}]
}
```

---

## Security Implementation

| Concern | Implementation |
|---|---|
| Authentication | JWT (HS256), bcrypt password hashing |
| Transport | HTTPS enforced in production |
| API credentials | IBM Cloud Secrets Manager; .env for local |
| Input validation | Pydantic v2 strict validation on all endpoints |
| SQL injection | SQLAlchemy ORM (parameterized queries) |
| XSS prevention | Security headers (X-Content-Type-Options, etc.) |
| CORS | Restricted to configured origins |
| Rate limiting | Configurable per-minute limit |
| Data minimization | Health conditions stored client-side only |
| Logging | Structured logging; no sensitive data in logs |

---

## Responsible AI Implementation

| Principle | Implementation |
|---|---|
| No invented data | AQI values only from real APIs or labeled as simulated |
| No medical diagnosis | Explicit disclaimers on all recommendations |
| Source citation | All policy claims reference original documents |
| Forecast uncertainty | Every prediction includes confidence intervals |
| Data quality labels | measurements tagged measured/calculated/estimated |
| Fallback transparency | "Data unavailable" shown rather than fabricated values |
| User consent | Optional health data collected with clear notice |

---

## Database Schema Summary

| Table | Purpose |
|---|---|
| `users` | User accounts |
| `user_preferences` | City, age group, health conditions, alert settings |
| `monitoring_stations` | AQI monitoring station registry |
| `aqi_measurements` | Historical AQI readings |
| `forecast_records` | Model predictions with confidence intervals |
| `health_recommendations` | Cached recommendations by city/category/age |
| `alerts` | Active and historical alerts |
| `chat_messages` | Chat session history |
| `knowledge_documents` | RAG knowledge base document registry |

---

## API Rate Limits

| Endpoint | Default Limit |
|---|---|
| `/api/aqi/*` | 60 req/min |
| `/api/chat` | 20 req/min |
| `/api/auth/*` | 10 req/min |
| `/api/reports` | 5 req/min |

---

*Documentation generated for Air-UP v1.0.0*
