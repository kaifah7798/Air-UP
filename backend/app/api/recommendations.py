"""API – Recommendations endpoints"""
from fastapi import APIRouter, Query, Request
from typing import Optional

from app.schemas.schemas import DailyRecommendationsResponse, CommunityRecommendationsResponse

router = APIRouter()


@router.get("/daily", response_model=DailyRecommendationsResponse)
async def get_daily_recommendations(
    request: Request,
    city: str = Query(default="Delhi"),
    age_group: str = Query(default="adult"),
    health_conditions: str = Query(default=""),
    outdoor_frequency: str = Query(default="sometimes"),
):
    """Get personalized daily health recommendations."""
    orchestrator = request.app.state.orchestrator
    current = await orchestrator.aqi_agent.get_current(city=city)
    conditions = [c.strip() for c in health_conditions.split(",") if c.strip()]
    return await orchestrator.health_agent.get_recommendations(
        city=city,
        aqi_value=current.aqi_value,
        aqi_category=current.aqi_category,
        age_group=age_group,
        health_conditions=conditions,
        outdoor_frequency=outdoor_frequency,
        pm25=current.pollutants.pm25,
        pm10=current.pollutants.pm10,
    )


@router.get("/community", response_model=CommunityRecommendationsResponse)
async def get_community_recommendations(
    request: Request,
    city: str = Query(default="Delhi"),
):
    """Get community-level recommendations and campaign suggestions."""
    orchestrator = request.app.state.orchestrator
    current = await orchestrator.aqi_agent.get_current(city=city)
    return await orchestrator.community_agent.get_community_recommendations(
        city=city,
        aqi_value=current.aqi_value,
        aqi_category=current.aqi_category,
        pollutants=current.pollutants.model_dump(),
    )
