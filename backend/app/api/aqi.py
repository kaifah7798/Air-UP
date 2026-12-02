"""
API – AQI endpoints
GET /api/aqi/current
GET /api/aqi/history
GET /api/aqi/nearby
GET /api/aqi/forecast
"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from typing import Optional

from app.schemas.schemas import (
    AQICurrentResponse, AQIHistoryResponse, AQINearbyResponse, ForecastResponse
)

router = APIRouter()


@router.get("/current", response_model=AQICurrentResponse)
async def get_current_aqi(
    request: Request,
    city: str = Query(default="Delhi", description="City name"),
    lat: Optional[float] = Query(default=None),
    lon: Optional[float] = Query(default=None),
):
    """Retrieve current AQI for a city or coordinate."""
    return await request.app.state.orchestrator.aqi_agent.get_current(city=city, lat=lat, lon=lon)


@router.get("/history", response_model=AQIHistoryResponse)
async def get_aqi_history(
    request: Request,
    city: str = Query(default="Delhi"),
    hours: int = Query(default=48, ge=1, le=168),
):
    """Retrieve historical AQI readings for the past N hours."""
    return await request.app.state.orchestrator.aqi_agent.get_history(city=city, hours=hours)


@router.get("/nearby", response_model=AQINearbyResponse)
async def get_nearby_stations(
    request: Request,
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    radius_km: float = Query(default=25.0, ge=1, le=100),
):
    """Find monitoring stations near a coordinate."""
    return await request.app.state.orchestrator.aqi_agent.get_nearby_stations(lat=lat, lon=lon, radius_km=radius_km)


@router.get("/forecast", response_model=ForecastResponse)
async def get_forecast(
    request: Request,
    city: str = Query(default="Delhi"),
    hours: int = Query(default=72, ge=24, le=72),
):
    """Get AQI forecast for the next 24–72 hours."""
    orchestrator = request.app.state.orchestrator
    current = await orchestrator.aqi_agent.get_current(city=city)
    history = await orchestrator.aqi_agent.get_history(city=city, hours=48)
    history_points = [
        {"aqi": p.aqi_value, "ts": p.timestamp.isoformat()}
        for p in history.history
    ]
    return await orchestrator.forecasting_agent.get_forecast(
        city=city,
        current_aqi=current.aqi_value,
        history=history_points,
        horizon_hours=hours,
    )


@router.get("/dashboard")
async def get_dashboard(
    request: Request,
    city: str = Query(default="Delhi"),
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    age_group: str = Query(default="adult"),
    health_conditions: str = Query(default=""),
    outdoor_frequency: str = Query(default="sometimes"),
):
    """
    Full dashboard data: current AQI + forecast + recommendations + community.
    This is the primary endpoint used by the frontend dashboard.
    """
    orchestrator = request.app.state.orchestrator
    conditions = [c.strip() for c in health_conditions.split(",") if c.strip()]
    return await orchestrator.get_dashboard_data(
        city=city,
        lat=lat,
        lon=lon,
        user_profile={
            "age_group": age_group,
            "health_conditions": conditions,
            "outdoor_frequency": outdoor_frequency,
        },
    )
