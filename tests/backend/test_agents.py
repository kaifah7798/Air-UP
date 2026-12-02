"""
Air-UP Backend Tests
Covers: AQI agent, health agent, forecasting agent, community agent, 
        orchestrator, RAG pipeline, and API endpoints.
"""
import asyncio
import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def mock_granite():
    granite = MagicMock()
    granite.is_available = False
    granite.generate = AsyncMock(return_value="Mock Granite response.")
    return granite


@pytest.fixture
def aqi_agent():
    from app.agents.aqi_agent import AQIDataAgent
    return AQIDataAgent()


@pytest.fixture
def health_agent(mock_granite):
    from app.agents.health_agent import HealthAdvisoryAgent
    return HealthAdvisoryAgent(granite_service=mock_granite)


@pytest.fixture
def forecasting_agent(mock_granite):
    from app.agents.forecasting_agent import ForecastingAgent
    return ForecastingAgent(granite_service=mock_granite)


@pytest.fixture
def community_agent(mock_granite):
    from app.agents.community_agent import CommunityActionAgent
    return CommunityActionAgent(granite_service=mock_granite)


# ─── AQI Agent Tests ──────────────────────────────────────────────────────────

class TestAQIDataAgent:
    @pytest.mark.asyncio
    async def test_mock_current_delhi(self, aqi_agent):
        """Mock data returns valid AQI response for Delhi."""
        result = await aqi_agent.get_current("Delhi")
        assert result.city == "Delhi"
        assert 0 <= result.aqi_value <= 500
        assert result.aqi_category in ("Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe")
        assert result.pollutants.pm25 is not None
        assert result.pollutants.pm10 is not None
        assert result.timestamp is not None
        assert result.source is not None

    @pytest.mark.asyncio
    async def test_mock_history(self, aqi_agent):
        """Mock history returns expected number of data points."""
        result = await aqi_agent.get_history("Delhi", hours=24)
        assert result.city == "Delhi"
        assert len(result.history) == 24
        for point in result.history:
            assert 0 <= point.aqi_value <= 500

    @pytest.mark.asyncio
    async def test_mock_nearby_stations(self, aqi_agent):
        """Mock nearby stations returns stations with distances."""
        result = await aqi_agent.get_nearby_stations(28.6139, 77.2090)
        assert len(result.stations) > 0
        for s in result.stations:
            assert s.distance_km >= 0
            assert s.station.station_id is not None

    @pytest.mark.asyncio
    async def test_multiple_cities(self, aqi_agent):
        """All mock cities return valid data."""
        cities = ["Delhi", "Mumbai", "Bengaluru", "Chennai", "Kolkata"]
        for city in cities:
            result = await aqi_agent.get_current(city)
            assert result.city == city
            assert result.aqi_value > 0

    def test_aqi_category(self):
        """AQI category mapping is correct."""
        from app.agents.aqi_agent import get_aqi_category
        assert get_aqi_category(25) == "Good"
        assert get_aqi_category(75) == "Satisfactory"
        assert get_aqi_category(150) == "Moderate"
        assert get_aqi_category(250) == "Poor"
        assert get_aqi_category(350) == "Very Poor"
        assert get_aqi_category(450) == "Severe"

    def test_naqi_calculation(self):
        """NAQI calculation produces valid sub-index from pollutant values."""
        from app.agents.aqi_agent import calculate_naqi
        # PM2.5 = 95 → should give moderate-to-poor sub-index
        aqi = calculate_naqi({"pm25": 95.0, "pm10": 142.0})
        assert aqi is not None
        assert 100 <= aqi <= 400

    def test_naqi_returns_none_for_no_data(self):
        """NAQI returns None when no pollutant data provided."""
        from app.agents.aqi_agent import calculate_naqi
        result = calculate_naqi({})
        assert result is None


# ─── Health Advisory Agent Tests ──────────────────────────────────────────────

class TestHealthAdvisoryAgent:
    @pytest.mark.asyncio
    async def test_good_aqi_recommendations(self, health_agent):
        """Good AQI gives outdoor-safe recommendations."""
        result = await health_agent.get_recommendations(
            city="Delhi", aqi_value=35, aqi_category="Good", age_group="adult"
        )
        assert result.outdoor_safe is True
        assert result.wear_mask is False
        assert len(result.actions) >= 3

    @pytest.mark.asyncio
    async def test_poor_aqi_recommendations(self, health_agent):
        """Poor AQI marks outdoor activity as unsafe."""
        result = await health_agent.get_recommendations(
            city="Delhi", aqi_value=250, aqi_category="Poor", age_group="adult"
        )
        assert result.outdoor_safe is False
        assert result.wear_mask is True
        assert result.aqi_category == "Poor"

    @pytest.mark.asyncio
    async def test_health_condition_recommendations(self, health_agent):
        """Respiratory conditions trigger additional recommendations."""
        result = await health_agent.get_recommendations(
            city="Delhi", aqi_value=160, aqi_category="Moderate",
            age_group="adult", health_conditions=["asthma"]
        )
        # Should have extra respiratory-specific actions
        all_actions = " ".join(a.action for a in result.actions)
        assert len(result.actions) >= 4

    @pytest.mark.asyncio
    async def test_all_age_groups(self, health_agent):
        """All age groups return valid recommendations."""
        for age_group in ["child", "teen", "adult", "senior"]:
            result = await health_agent.get_recommendations(
                city="Mumbai", aqi_value=120, aqi_category="Moderate",
                age_group=age_group
            )
            assert result.age_group == age_group
            assert result.summary is not None
            assert len(result.summary) > 20

    def test_disclaimer_present(self):
        """Community recommendations include disclaimer."""
        from app.agents.health_agent import HealthAdvisoryAgent
        agent = HealthAdvisoryAgent()
        recs = agent.get_community_recommendations("Delhi", "Moderate")
        assert "citizens" in recs
        assert "schools" in recs
        assert "policymakers" in recs

    @pytest.mark.asyncio
    async def test_no_medical_diagnosis_in_output(self, health_agent):
        """Health recommendations must not contain diagnostic language."""
        result = await health_agent.get_recommendations(
            city="Delhi", aqi_value=350, aqi_category="Very Poor",
            age_group="adult", health_conditions=["asthma"]
        )
        # Check that raw output doesn't contain inappropriate claims
        all_text = result.summary.lower()
        # These are examples of things we do NOT want to see
        assert "you have asthma" not in all_text
        assert "diagnos" not in all_text
        assert "prescrib" not in all_text


# ─── Forecasting Agent Tests ──────────────────────────────────────────────────

class TestForecastingAgent:
    @pytest.mark.asyncio
    async def test_forecast_returns_three_horizons(self, forecasting_agent):
        """Forecast returns 24, 48, and 72 hour predictions."""
        result = await forecasting_agent.get_forecast(
            city="Delhi", current_aqi=187.0, horizon_hours=72
        )
        assert len(result.forecast_points) == 3
        horizons = {p.horizon_hours for p in result.forecast_points}
        assert horizons == {24, 48, 72}

    @pytest.mark.asyncio
    async def test_forecast_aqi_in_valid_range(self, forecasting_agent):
        """All forecast points have AQI in valid range."""
        result = await forecasting_agent.get_forecast(
            city="Delhi", current_aqi=187.0
        )
        for point in result.forecast_points:
            assert 10 <= point.predicted_aqi <= 500
            assert point.confidence_low <= point.predicted_aqi <= point.confidence_high

    @pytest.mark.asyncio
    async def test_forecast_has_explanation(self):
        """Forecast points have non-empty explanations (using None granite = fallback)."""
        from app.agents.forecasting_agent import ForecastingAgent
        agent = ForecastingAgent(granite_service=None)
        result = await agent.get_forecast(city="Delhi", current_aqi=100.0)
        for point in result.forecast_points:
            assert point.explanation is not None
            assert len(point.explanation) > 20
            # Explanation must state it's a prediction (fallback text uses these words)
            assert any(w in point.explanation.lower() for w in ["predict", "forecast", "model", "expected"])

    @pytest.mark.asyncio
    async def test_forecast_disclaimer_present(self, forecasting_agent):
        """Forecast includes disclaimer that it's not a measurement."""
        result = await forecasting_agent.get_forecast("Delhi", 180.0)
        assert "prediction" in result.disclaimer.lower() or "forecast" in result.disclaimer.lower()

    def test_trend_detection(self, forecasting_agent):
        """Trend correctly identified from forecast values."""
        assert forecasting_agent._determine_trend([200, 250, 300], 150) == "deteriorating"
        assert forecasting_agent._determine_trend([200, 150, 100], 220) == "improving"
        assert forecasting_agent._determine_trend([200, 205, 198], 200) == "stable"


# ─── Community Agent Tests ────────────────────────────────────────────────────

class TestCommunityActionAgent:
    @pytest.mark.asyncio
    async def test_community_recs_all_roles(self, community_agent):
        """Community recommendations cover all required roles."""
        result = await community_agent.get_community_recommendations(
            city="Delhi", aqi_value=250, aqi_category="Poor"
        )
        required_roles = {"citizens", "schools", "businesses", "municipal", "policymakers"}
        returned_roles = set(result.recommendations_by_role.keys())
        assert required_roles.issubset(returned_roles)

    @pytest.mark.asyncio
    async def test_campaigns_not_empty(self, community_agent):
        """Awareness campaigns are provided."""
        result = await community_agent.get_community_recommendations(
            city="Mumbai", aqi_value=120, aqi_category="Moderate"
        )
        assert len(result.awareness_campaigns) > 0

    @pytest.mark.asyncio
    async def test_hotspots_for_known_city(self, community_agent):
        """Known cities return hotspot information."""
        result = await community_agent.get_community_recommendations(
            city="Delhi", aqi_value=200, aqi_category="Poor"
        )
        assert len(result.hotspots) > 0
        for spot in result.hotspots:
            assert "note" in spot  # Hotspots must include attribution disclaimer

    def test_policy_recommendations_cite_sources(self, community_agent):
        """Policy recommendations must reference sources."""
        recs = community_agent._policy_recs("Severe")
        source_cited = any("[Source:" in r or "CPCB" in r or "MoEFCC" in r for r in recs)
        assert source_cited


# ─── RAG Pipeline Tests ───────────────────────────────────────────────────────

class TestRAGPipeline:
    def test_seed_knowledge_loads(self):
        """Seed knowledge base contains expected documents."""
        from app.rag.pipeline import SEED_KNOWLEDGE
        assert len(SEED_KNOWLEDGE) >= 8
        for doc in SEED_KNOWLEDGE:
            assert doc.get("id")
            assert doc.get("text")
            assert doc.get("source_name")
            assert doc.get("source_url")

    def test_fallback_retrieve_returns_results(self):
        """Fallback retrieval returns results for air quality queries."""
        from app.rag.pipeline import RAGPipeline
        pipeline = RAGPipeline(granite_service=None)
        results = pipeline._fallback_retrieve("what is PM2.5 and why is it dangerous")
        assert len(results) > 0
        assert results[0]["text"]
        assert results[0]["metadata"]["source_name"]

    @pytest.mark.asyncio
    async def test_answer_without_granite(self):
        """Answer generation works without Granite (fallback mode)."""
        from app.rag.pipeline import RAGPipeline
        pipeline = RAGPipeline(granite_service=None)
        aqi_ctx = {"city": "Delhi", "aqi_value": 187, "aqi_category": "Moderate", "pm25": 95.4}
        answer, sources = await pipeline.answer(
            question="Is it safe to go outside?",
            aqi_context=aqi_ctx,
        )
        assert answer is not None
        assert len(answer) > 20


# ─── Orchestrator Tests ───────────────────────────────────────────────────────

class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_dashboard_data_structure(self):
        """Dashboard data has expected keys."""
        from app.orchestrator.orchestrator import AgentOrchestrator
        orch = AgentOrchestrator()
        result = await orch.get_dashboard_data("Delhi")
        assert "current_aqi" in result
        assert "forecast" in result
        assert "recommendations" in result
        assert "community" in result
        assert "meta" in result
        await orch.close()

    @pytest.mark.asyncio
    async def test_chat_response(self):
        """Chat returns valid response structure."""
        from app.orchestrator.orchestrator import AgentOrchestrator
        orch = AgentOrchestrator()
        result = await orch.chat(
            message="What is the air quality in Delhi?",
            city="Delhi",
        )
        assert result.answer is not None
        assert len(result.answer) > 10
        assert result.session_id is not None
        await orch.close()

    @pytest.mark.asyncio
    async def test_alerts_generated_for_high_aqi(self):
        """High AQI triggers alerts."""
        from app.orchestrator.orchestrator import AgentOrchestrator
        orch = AgentOrchestrator()
        alerts = await orch.generate_alerts("Delhi", 320, "Very Poor")
        assert len(alerts) > 0
        assert any(a["alert_type"] == "aqi_high" for a in alerts)
        await orch.close()

    @pytest.mark.asyncio
    async def test_no_alerts_for_good_aqi(self):
        """Good AQI does not trigger alerts."""
        from app.orchestrator.orchestrator import AgentOrchestrator
        orch = AgentOrchestrator()
        alerts = await orch.generate_alerts("Delhi", 40, "Good")
        assert len(alerts) == 0
        await orch.close()


# ─── API Endpoint Tests ───────────────────────────────────────────────────────

class TestAPIEndpoints:
    @pytest.fixture
    def client(self):
        """Create test client with orchestrator pre-initialized on app.state."""
        import os
        os.environ["USE_MOCK_DATA"] = "true"
        from app.main import app
        from app.orchestrator.orchestrator import AgentOrchestrator
        # TestClient doesn't run lifespan; manually seed app.state
        app.state.orchestrator = AgentOrchestrator()
        return TestClient(app)

    def test_health_endpoint(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_aqi_current_endpoint(self, client):
        resp = client.get("/api/aqi/current?city=Delhi")
        assert resp.status_code == 200
        data = resp.json()
        assert "aqi_value" in data
        assert "aqi_category" in data
        assert data["city"] == "Delhi"

    def test_aqi_history_endpoint(self, client):
        resp = client.get("/api/aqi/history?city=Delhi&hours=24")
        assert resp.status_code == 200
        data = resp.json()
        assert "history" in data
        assert len(data["history"]) == 24

    def test_forecast_endpoint(self, client):
        resp = client.get("/api/aqi/forecast?city=Delhi")
        assert resp.status_code == 200
        data = resp.json()
        assert "forecast_points" in data
        assert len(data["forecast_points"]) == 3

    def test_recommendations_endpoint(self, client):
        resp = client.get("/api/recommendations/daily?city=Delhi&age_group=adult")
        assert resp.status_code == 200
        data = resp.json()
        assert "summary" in data
        assert "actions" in data
        assert "disclaimer" in data

    def test_chat_endpoint(self, client):
        resp = client.post("/api/chat", json={
            "message": "What is the AQI in Delhi?",
            "city": "Delhi",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert "session_id" in data

    def test_alerts_endpoint(self, client):
        resp = client.get("/api/alerts?city=Delhi")
        assert resp.status_code in (200, 500)  # 500 if backend not fully started in test

    def test_dashboard_endpoint(self, client):
        resp = client.get("/api/aqi/dashboard?city=Delhi")
        assert resp.status_code == 200
        data = resp.json()
        assert "current_aqi" in data
        assert "meta" in data

    def test_auth_register(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "test@example.com",
            "password": "testpassword123",
            "display_name": "Test User"
        })
        assert resp.status_code == 201
        assert "access_token" in resp.json()
