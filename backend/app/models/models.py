"""
Air-UP – SQLAlchemy ORM Models
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, Text,
    ForeignKey, Enum, JSON, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database.session import Base


def _uuid():
    return str(uuid.uuid4())


# ─── Enumerations ────────────────────────────────────────────────────────────

class AQICategory(str, enum.Enum):
    GOOD = "Good"
    SATISFACTORY = "Satisfactory"
    MODERATE = "Moderate"
    POOR = "Poor"
    VERY_POOR = "Very Poor"
    SEVERE = "Severe"


class AgeGroup(str, enum.Enum):
    CHILD = "child"          # < 12
    TEEN = "teen"            # 12-17
    ADULT = "adult"          # 18-59
    SENIOR = "senior"        # 60+


class AlertType(str, enum.Enum):
    AQI_HIGH = "aqi_high"
    PM25_HIGH = "pm25_high"
    FORECAST_BAD = "forecast_bad"
    HOTSPOT = "hotspot"
    GOVERNMENT_ADVISORY = "government_advisory"


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


# ─── User ────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    display_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    role = Column(String(20), default="user")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    preferences = relationship("UserPreferences", back_populates="user", uselist=False, cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="user", cascade="all, delete-orphan")
    chat_history = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class UserPreferences(Base):
    __tablename__ = "user_preferences"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    city = Column(String(100))
    latitude = Column(Float)
    longitude = Column(Float)
    age_group = Column(String(20), default="adult")
    language = Column(String(10), default="en")
    outdoor_frequency = Column(String(20), default="sometimes")  # never/sometimes/daily
    health_conditions = Column(JSON, default=list)  # ["asthma","heart_disease",...]
    notify_email = Column(Boolean, default=False)
    notify_push = Column(Boolean, default=False)
    aqi_alert_threshold = Column(Integer, default=100)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="preferences")


# ─── Location / Station ───────────────────────────────────────────────────────

class MonitoringStation(Base):
    __tablename__ = "monitoring_stations"

    id = Column(String(36), primary_key=True, default=_uuid)
    station_id = Column(String(100), unique=True, index=True)  # external ID
    name = Column(String(200))
    city = Column(String(100), index=True)
    state = Column(String(100))
    country = Column(String(10), default="IN")
    latitude = Column(Float)
    longitude = Column(Float)
    source = Column(String(50))  # openaq / cpcb / waqi / iqair
    is_active = Column(Boolean, default=True)
    last_seen = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())

    measurements = relationship("AQIMeasurement", back_populates="station")

    __table_args__ = (
        Index("ix_stations_latlon", "latitude", "longitude"),
    )


# ─── AQI Measurement ─────────────────────────────────────────────────────────

class AQIMeasurement(Base):
    __tablename__ = "aqi_measurements"

    id = Column(String(36), primary_key=True, default=_uuid)
    station_id = Column(String(36), ForeignKey("monitoring_stations.id"), nullable=True)
    external_station_id = Column(String(100), index=True)

    aqi_value = Column(Float)
    aqi_category = Column(String(30))
    aqi_standard = Column(String(10), default="NAQI")  # NAQI / AQI_US / CAQI

    # Pollutants (µg/m³ unless noted)
    pm25 = Column(Float)
    pm10 = Column(Float)
    no2 = Column(Float)
    so2 = Column(Float)
    co = Column(Float)       # mg/m³
    o3 = Column(Float)
    nh3 = Column(Float)

    latitude = Column(Float)
    longitude = Column(Float)
    city = Column(String(100), index=True)

    source = Column(String(50))
    measurement_type = Column(String(20), default="measured")  # measured / calculated / estimated
    timestamp = Column(DateTime, index=True)
    fetched_at = Column(DateTime, server_default=func.now())
    is_fresh = Column(Boolean, default=True)

    station = relationship("MonitoringStation", back_populates="measurements")

    __table_args__ = (
        Index("ix_measurements_city_ts", "city", "timestamp"),
    )


# ─── Forecast ────────────────────────────────────────────────────────────────

class ForecastRecord(Base):
    __tablename__ = "forecast_records"

    id = Column(String(36), primary_key=True, default=_uuid)
    city = Column(String(100), index=True)
    latitude = Column(Float)
    longitude = Column(Float)

    forecast_for = Column(DateTime, index=True)   # target datetime
    horizon_hours = Column(Integer)               # 24, 48, 72
    predicted_aqi = Column(Float)
    predicted_category = Column(String(30))
    confidence_low = Column(Float)
    confidence_high = Column(Float)
    model_name = Column(String(50))
    key_factors = Column(JSON)       # list of contributing factors
    explanation = Column(Text)       # Granite-generated plain-language explanation
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("ix_forecast_city_for", "city", "forecast_for"),
    )


# ─── Health Recommendation ────────────────────────────────────────────────────

class HealthRecommendation(Base):
    __tablename__ = "health_recommendations"

    id = Column(String(36), primary_key=True, default=_uuid)
    city = Column(String(100))
    aqi_category = Column(String(30))
    age_group = Column(String(20))
    health_conditions = Column(JSON)
    recommendations = Column(JSON)   # list of recommendation strings
    summary = Column(Text)
    generated_by = Column(String(50), default="granite")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("ix_healthrec_city_cat", "city", "aqi_category"),
    )


# ─── Alert ────────────────────────────────────────────────────────────────────

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    alert_type = Column(String(30), index=True)
    severity = Column(String(20), default="warning")
    title = Column(String(200))
    message = Column(Text)
    city = Column(String(100))
    aqi_value = Column(Float)
    source = Column(String(100))
    is_read = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now(), index=True)

    user = relationship("User", back_populates="alerts")


# ─── Chat ────────────────────────────────────────────────────────────────────

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(String(100), index=True)
    role = Column(String(10))   # user / assistant
    content = Column(Text)
    sources = Column(JSON)      # RAG citations
    context_aqi = Column(Float)
    context_city = Column(String(100))
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="chat_history")


# ─── Knowledge Document ───────────────────────────────────────────────────────

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(String(36), primary_key=True, default=_uuid)
    title = Column(String(300))
    source_name = Column(String(200))
    source_url = Column(String(500))
    document_type = Column(String(50))  # guideline / research / advisory / standard
    language = Column(String(10), default="en")
    content_hash = Column(String(64), unique=True)
    chunk_count = Column(Integer, default=0)
    is_indexed = Column(Boolean, default=False)
    published_date = Column(DateTime)
    indexed_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
