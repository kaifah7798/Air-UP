"""API – Health and AQI endpoints"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from app.schemas.schemas import HealthCheck, AQICurrentResponse, AQIHistoryResponse, AQINearbyResponse, ForecastResponse
from app.core.config import settings

router = APIRouter()

@router.get("/health", response_model=HealthCheck)
async def health_check():
    return HealthCheck(status="ok", version="1.0.0", environment=settings.app_env)
