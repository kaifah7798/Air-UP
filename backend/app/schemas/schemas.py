"""
Air-UP – Pydantic Schemas (request/response DTOs)
"""
from __future__ import annotations
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, field_validator


# ─── Common ──────────────────────────────────────────────────────────────────

class HealthCheck(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    environment: str


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Any]


# ─── Auth ─────────────────────────────────────────────────────────────────────

class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    display_name: Optional[str] = None


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    id: str
    email: str
    display_name: Optional[str]
    is_active: bool
    is_verified: bool
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── User Preferences ─────────────────────────────────────────────────────────

class UserPreferencesRequest(BaseModel):
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    age_group: Optional[str] = "adult"
    language: Optional[str] = "en"
    outdoor_frequency: Optional[str] = "sometimes"
    health_conditions: Optional[List[str]] = []
    notify_email: Optional[bool] = False
    notify_push: Optional[bool] = False
    aqi_alert_threshold: Optional[int] = 100


class UserPreferencesResponse(UserPreferencesRequest):
    id: str
    user_id: str

    model_config = {"from_attributes": True}


# ─── AQI ─────────────────────────────────────────────────────────────────────

class PollutantBreakdown(BaseModel):
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    no2: Optional[float] = None
    so2: Optional[float] = None
    co: Optional[float] = None
    o3: Optional[float] = None
    nh3: Optional[float] = None


class StationInfo(BaseModel):
    station_id: str
    name: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    source: str


class AQICurrentResponse(BaseModel):
    aqi_value: float
    aqi_category: str
    aqi_standard: str = "NAQI"
    city: str
    latitude: Optional[float]
    longitude: Optional[float]
    pollutants: PollutantBreakdown
    station: Optional[StationInfo]
    measurement_type: str  # measured / calculated / estimated
    timestamp: datetime
    data_age_minutes: float
    is_fresh: bool
    source: str
    disclaimer: str = "Data provided as-is. Do not use for medical decisions."


class AQIHistoryPoint(BaseModel):
    timestamp: datetime
    aqi_value: float
    aqi_category: str
    pm25: Optional[float]
    pm10: Optional[float]


class AQIHistoryResponse(BaseModel):
    city: str
    history: List[AQIHistoryPoint]
    period_hours: int


class NearbyStation(BaseModel):
    station: StationInfo
    aqi_value: Optional[float]
    aqi_category: Optional[str]
    distance_km: float
    timestamp: Optional[datetime]


class AQINearbyResponse(BaseModel):
    city: str
    latitude: float
    longitude: float
    stations: List[NearbyStation]


# ─── Forecast ─────────────────────────────────────────────────────────────────

class ForecastPoint(BaseModel):
    forecast_for: datetime
    horizon_hours: int
    predicted_aqi: float
    predicted_category: str
    confidence_low: float
    confidence_high: float
    key_factors: List[str]
    explanation: str


class ForecastResponse(BaseModel):
    city: str
    generated_at: datetime
    model_name: str
    forecast_points: List[ForecastPoint]
    overall_trend: str  # improving / stable / deteriorating
    disclaimer: str = "Forecasts are predictions, not measurements. Accuracy may vary."


# ─── Recommendations ─────────────────────────────────────────────────────────

class DailyAction(BaseModel):
    time_of_day: str  # morning / afternoon / evening
    action: str
    priority: str  # high / medium / low
    rationale: Optional[str]


class DailyRecommendationsResponse(BaseModel):
    city: str
    aqi_value: float
    aqi_category: str
    age_group: str
    health_conditions: List[str]
    summary: str
    actions: List[DailyAction]
    outdoor_safe: bool
    wear_mask: bool
    generated_at: datetime
    disclaimer: str = "These recommendations are general guidance, not medical advice."


class CommunityRecommendationsResponse(BaseModel):
    city: str
    aqi_category: str
    recommendations_by_role: Dict[str, List[str]]
    awareness_campaigns: List[str]
    hotspots: List[Dict[str, Any]]
    generated_at: datetime


# ─── Alerts ──────────────────────────────────────────────────────────────────

class AlertResponse(BaseModel):
    id: str
    alert_type: str
    severity: str
    title: str
    message: str
    city: str
    aqi_value: Optional[float]
    source: Optional[str]
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertPreferencesRequest(BaseModel):
    aqi_alert_threshold: int = Field(ge=0, le=500)
    notify_email: bool = False
    notify_push: bool = False
    alert_types: Optional[List[str]] = None


# ─── Chat ─────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: Optional[str] = None
    city: Optional[str] = None
    include_forecast: bool = True


class ChatSource(BaseModel):
    title: str
    source_name: str
    url: Optional[str]
    published_date: Optional[str]


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: List[ChatSource] = []
    aqi_context: Optional[float] = None
    generated_at: datetime
    model: str = "granite"


# ─── Reports ─────────────────────────────────────────────────────────────────

class ReportRequest(BaseModel):
    city: str
    period_days: int = Field(default=7, ge=1, le=90)
    report_type: str = "summary"  # summary / detailed / community


class ReportResponse(BaseModel):
    report_id: str
    city: str
    period_days: int
    report_type: str
    summary: str
    sections: Dict[str, Any]
    generated_at: datetime
    download_url: Optional[str]
