"""
Multi-Agent Orchestrator
Coordinates all four Air-UP agents to produce a unified dashboard response.
Implements structured JSON data exchange between agents.
"""
from __future__ import annotations
import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from app.agents.aqi_agent import AQIDataAgent
from app.agents.health_agent import HealthAdvisoryAgent
from app.agents.forecasting_agent import ForecastingAgent
from app.agents.community_agent import CommunityActionAgent
from app.services.granite_service import GraniteService
from app.rag.pipeline import RAGPipeline
from app.schemas.schemas import (
    AQICurrentResponse, DailyRecommendationsResponse,
    ForecastResponse, CommunityRecommendationsResponse, ChatResponse, ChatSource,
)

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """
    Coordinates the four Air-UP agents in a structured workflow:
    1. AQI Data Agent → retrieves and validates current air quality
    2. Forecasting Agent → predicts next 24/48/72h (can run in parallel)
    3. Health Advisory Agent → generates personalized recommendations
    4. Community Action Agent → creates community-level insights
    5. IBM Granite → produces unified natural language summaries
    """

    def __init__(self):
        self.granite = GraniteService()
        self.aqi_agent = AQIDataAgent()
        self.health_agent = HealthAdvisoryAgent(granite_service=self.granite)
        self.forecasting_agent = ForecastingAgent(granite_service=self.granite)
        self.community_agent = CommunityActionAgent(granite_service=self.granite)
        self.rag = RAGPipeline(granite_service=self.granite)
        logger.info(
            f"[Orchestrator] Initialized. "
            f"Granite: {'✓' if self.granite.is_available else '✗ (fallback mode)'}"
        )

    async def get_dashboard_data(
        self,
        city: str,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Full dashboard workflow: retrieve → forecast → recommend → community.
        Steps 1 and 2 run concurrently; steps 3 and 4 depend on step 1.
        """
        profile = user_profile or {}
        age_group = profile.get("age_group", "adult")
        health_conditions = profile.get("health_conditions", [])
        outdoor_frequency = profile.get("outdoor_frequency", "sometimes")

        logger.info(f"[Orchestrator] Dashboard request for {city} (user: {age_group})")

        # ── Step 1: AQI Data + History (can run in parallel with nothing else yet)
        try:
            current_aqi, history = await asyncio.gather(
                self.aqi_agent.get_current(city, lat, lon),
                self.aqi_agent.get_history(city, hours=48),
                return_exceptions=True,
            )
            if isinstance(current_aqi, Exception):
                logger.error(f"[Orchestrator] AQI fetch failed: {current_aqi}")
                current_aqi = None
            if isinstance(history, Exception):
                history = None
        except Exception as exc:
            logger.error(f"[Orchestrator] AQI step failed: {exc}")
            current_aqi = None
            history = None

        if current_aqi is None:
            return self._error_response(city, "AQI data temporarily unavailable.")

        aqi_value = current_aqi.aqi_value
        aqi_category = current_aqi.aqi_category

        # ── Step 2 & 3 & 4: Run forecast, health, and community in parallel
        history_points = (
            [{"aqi": p.aqi_value, "ts": p.timestamp.isoformat()} for p in history.history]
            if history else []
        )

        try:
            forecast, recommendations, community = await asyncio.gather(
                self.forecasting_agent.get_forecast(
                    city=city, current_aqi=aqi_value, history=history_points
                ),
                self.health_agent.get_recommendations(
                    city=city,
                    aqi_value=aqi_value,
                    aqi_category=aqi_category,
                    age_group=age_group,
                    health_conditions=health_conditions,
                    outdoor_frequency=outdoor_frequency,
                    pm25=current_aqi.pollutants.pm25,
                    pm10=current_aqi.pollutants.pm10,
                ),
                self.community_agent.get_community_recommendations(
                    city=city,
                    aqi_value=aqi_value,
                    aqi_category=aqi_category,
                    pollutants=current_aqi.pollutants.model_dump(),
                ),
                return_exceptions=True,
            )
        except Exception as exc:
            logger.error(f"[Orchestrator] Parallel agent step failed: {exc}")
            forecast = recommendations = community = None

        # Collect any agent errors but don't fail the whole response
        if isinstance(forecast, Exception):
            logger.warning(f"[Orchestrator] Forecast failed: {forecast}")
            forecast = None
        if isinstance(recommendations, Exception):
            logger.warning(f"[Orchestrator] Health agent failed: {recommendations}")
            recommendations = None
        if isinstance(community, Exception):
            logger.warning(f"[Orchestrator] Community agent failed: {community}")
            community = None

        # ── Step 5: Build final consolidated response
        return {
            "current_aqi": current_aqi.model_dump(),
            "history": history.model_dump() if history else None,
            "forecast": forecast.model_dump() if forecast else None,
            "recommendations": recommendations.model_dump() if recommendations else None,
            "community": community.model_dump() if community else None,
            "meta": {
                "orchestrator_version": "1.0.0",
                "agents_used": ["aqi_data", "forecasting", "health_advisory", "community_action"],
                "granite_available": self.granite.is_available,
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
        }

    async def chat(
        self,
        message: str,
        session_id: Optional[str] = None,
        city: Optional[str] = None,
        user_profile: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> ChatResponse:
        """
        Handle a chat message using RAG + Granite.
        Fetches live AQI context if a city is provided.
        """
        session_id = session_id or str(uuid.uuid4())
        conversation_history = conversation_history or []

        # Fetch live AQI context if city is provided
        aqi_context = None
        if city:
            try:
                aqi = await self.aqi_agent.get_current(city)
                aqi_context = {
                    "city": aqi.city,
                    "aqi_value": aqi.aqi_value,
                    "aqi_category": aqi.aqi_category,
                    "pm25": aqi.pollutants.pm25,
                    "pm10": aqi.pollutants.pm10,
                    "timestamp": aqi.timestamp.isoformat(),
                    "source": aqi.source,
                }
            except Exception as exc:
                logger.warning(f"[Orchestrator] Chat AQI fetch failed: {exc}")

        # RAG retrieval + answer generation
        try:
            answer, sources_meta = await self.rag.answer(
                question=message,
                aqi_context=aqi_context,
                user_profile=user_profile,
            )
        except Exception as exc:
            logger.error(f"[Orchestrator] RAG failed: {exc}")
            answer = "I'm having trouble generating a response right now. Please try again in a moment."
            sources_meta = []

        # Format sources
        sources = [
            ChatSource(
                title=s.get("source_name", "Reference"),
                source_name=s.get("source_name", ""),
                url=s.get("source_url", ""),
                published_date=s.get("published_date", ""),
            )
            for s in sources_meta
            if s.get("source_name")
        ]

        return ChatResponse(
            session_id=session_id,
            answer=answer,
            sources=sources,
            aqi_context=aqi_context.get("aqi_value") if aqi_context else None,
            generated_at=datetime.now(timezone.utc),
            model="granite" if self.granite.is_available else "fallback",
        )

    async def generate_alerts(
        self, city: str, current_aqi: float, aqi_category: str, forecast=None
    ) -> List[Dict[str, Any]]:
        """Generate contextual alerts based on AQI and forecast."""
        alerts = []
        now = datetime.now(timezone.utc)

        THRESHOLDS = {
            "aqi_high": 150,
            "pm25_high": 60.1,
            "forecast_bad": 200,
        }

        if current_aqi >= THRESHOLDS["aqi_high"]:
            severity = "critical" if current_aqi >= 300 else "warning"
            alerts.append({
                "alert_type": "aqi_high",
                "severity": severity,
                "title": f"{'Critical' if severity == 'critical' else 'High'} AQI Alert – {city}",
                "message": (
                    f"Current AQI in {city} is {current_aqi} ({aqi_category}). "
                    f"{'Health emergency conditions. Stay indoors immediately.' if current_aqi >= 300 else 'Sensitive groups should limit outdoor exposure.'}"
                ),
                "city": city,
                "aqi_value": current_aqi,
                "source": "aqi_data_agent",
                "created_at": now.isoformat(),
            })

        if forecast:
            for point in forecast.get("forecast_points", []):
                if point.get("predicted_aqi", 0) >= THRESHOLDS["forecast_bad"]:
                    alerts.append({
                        "alert_type": "forecast_bad",
                        "severity": "warning",
                        "title": f"Forecast Alert – Poor Air Quality Expected in {city}",
                        "message": (
                            f"Air quality in {city} is forecast to reach {point['predicted_aqi']} "
                            f"({point['predicted_category']}) in {point['horizon_hours']} hours. "
                            f"Consider adjusting outdoor plans."
                        ),
                        "city": city,
                        "aqi_value": point.get("predicted_aqi"),
                        "source": "forecasting_agent",
                        "created_at": now.isoformat(),
                    })
                    break  # Only alert for the first bad forecast window

        return alerts

    def _error_response(self, city: str, message: str) -> Dict[str, Any]:
        return {
            "current_aqi": None,
            "history": None,
            "forecast": None,
            "recommendations": None,
            "community": None,
            "error": message,
            "meta": {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "status": "partial_failure",
            },
        }

    async def close(self):
        await self.aqi_agent.close()
