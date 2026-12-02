"""API – Alerts endpoints"""
from fastapi import APIRouter, Query, Request
from typing import List
from app.schemas.schemas import AlertResponse, AlertPreferencesRequest

router = APIRouter()


@router.get("", response_model=List[dict])
async def get_alerts(
    request: Request,
    city: str = Query(default="Delhi"),
):
    """Get active alerts for a city."""
    orchestrator = request.app.state.orchestrator
    current = await orchestrator.aqi_agent.get_current(city=city)
    forecast = await orchestrator.forecasting_agent.get_forecast(
        city=city, current_aqi=current.aqi_value
    )
    alerts = await orchestrator.generate_alerts(
        city=city,
        current_aqi=current.aqi_value,
        aqi_category=current.aqi_category,
        forecast=forecast.model_dump(),
    )
    return alerts


@router.post("/preferences")
async def update_alert_preferences(prefs: AlertPreferencesRequest):
    """Update user alert preferences."""
    return {"status": "updated", "preferences": prefs.model_dump()}
