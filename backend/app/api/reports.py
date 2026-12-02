"""API – Reports endpoint"""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Query, Request
from app.schemas.schemas import ReportRequest, ReportResponse

router = APIRouter()


@router.get("", response_model=ReportResponse)
async def generate_report(
    request: Request,
    city: str = Query(default="Delhi"),
    period_days: int = Query(default=7, ge=1, le=90),
    report_type: str = Query(default="summary"),
):
    """Generate an air quality report for a city and time period."""
    orchestrator = request.app.state.orchestrator
    history = await orchestrator.aqi_agent.get_history(city=city, hours=period_days * 24)

    aqi_values = [p.aqi_value for p in history.history if p.aqi_value]
    avg_aqi = sum(aqi_values) / len(aqi_values) if aqi_values else 0

    # Find worst and best days
    if history.history:
        worst = max(history.history, key=lambda p: p.aqi_value)
        best = min(history.history, key=lambda p: p.aqi_value)
        worst_day = worst.timestamp.strftime("%Y-%m-%d")
        best_day = best.timestamp.strftime("%Y-%m-%d")
        worst_category = worst.aqi_category
    else:
        worst_day = best_day = "N/A"
        worst_category = "Unknown"

    report_data = orchestrator.community_agent.generate_report_summary(
        city=city, period_days=period_days, avg_aqi=avg_aqi,
        worst_category=worst_category, best_day=best_day, worst_day=worst_day,
    )

    return ReportResponse(
        report_id=str(uuid.uuid4()),
        city=city,
        period_days=period_days,
        report_type=report_type,
        summary=f"Air quality report for {city} over the past {period_days} days. Average AQI: {round(avg_aqi, 1)}.",
        sections=report_data,
        generated_at=datetime.now(timezone.utc),
        download_url=None,
    )
