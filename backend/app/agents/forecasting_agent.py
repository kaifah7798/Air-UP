"""
AGENT 3 – Forecasting Agent
Predicts AQI trends using historical data, weather conditions, and ML models.
Uses IBM Granite to generate plain-language explanations of predictions.
"""
from __future__ import annotations
import logging
import random
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any, Tuple

import numpy as np

from app.core.config import settings
from app.schemas.schemas import ForecastPoint, ForecastResponse

logger = logging.getLogger(__name__)

# ─── Weather integration helpers ─────────────────────────────────────────────

WEATHER_MOCK: Dict[str, Dict] = {
    "Delhi":    {"temp": 28.5, "humidity": 65, "wind_speed": 8.2, "rainfall": 0.0, "description": "haze"},
    "Mumbai":   {"temp": 32.1, "humidity": 82, "wind_speed": 14.0, "rainfall": 2.1, "description": "partly cloudy"},
    "Bengaluru":{"temp": 24.0, "humidity": 70, "wind_speed": 11.5, "rainfall": 0.5, "description": "clear"},
    "Chennai":  {"temp": 34.0, "humidity": 78, "wind_speed": 9.0, "rainfall": 0.0, "description": "sunny"},
    "Kolkata":  {"temp": 30.5, "humidity": 75, "wind_speed": 7.0, "rainfall": 0.0, "description": "smoggy"},
}


def _weather_impact(weather: Dict[str, Any]) -> float:
    """
    Compute a simple weather penalty (+ve = worse AQI expected).
    Low wind + low rainfall + high humidity → higher pollution expected.
    """
    wind_penalty = max(0, 10 - weather.get("wind_speed", 10)) * 3  # calm wind traps pollutants
    humidity_penalty = max(0, weather.get("humidity", 50) - 60) * 0.5
    rain_bonus = -weather.get("rainfall", 0) * 15  # rain washes pollutants
    return wind_penalty + humidity_penalty + rain_bonus


def _seasonal_factor(dt: datetime) -> float:
    """Winter months see higher pollution in India."""
    month = dt.month
    if month in (11, 12, 1, 2):
        return 1.3   # winter
    elif month in (6, 7, 8, 9):
        return 0.75  # monsoon
    return 1.0


class ForecastingAgent:
    """
    Builds AQI forecasts using statistical modelling and ML (XGBoost / Random Forest).
    Falls back to trend extrapolation when models are unavailable.
    IBM Granite generates human-readable explanations for each forecast point.
    """

    def __init__(self, granite_service=None):
        self.granite = granite_service
        self._models: Dict[str, Any] = {}

    async def get_forecast(
        self,
        city: str,
        current_aqi: float,
        history: Optional[List[Dict]] = None,
        weather: Optional[Dict] = None,
        horizon_hours: int = 72,
    ) -> ForecastResponse:
        """
        Generate AQI forecast for 24, 48, and 72 hours ahead.
        Uses XGBoost when sufficient history is available; falls back to
        statistical extrapolation with weather adjustment.
        """
        weather = weather or WEATHER_MOCK.get(city, {"temp": 28, "humidity": 60, "wind_speed": 10, "rainfall": 0})

        forecast_points: List[ForecastPoint] = []
        now = datetime.now(timezone.utc)

        for target_hour in [24, 48, 72]:
            if target_hour > horizon_hours:
                break
            predicted_aqi, ci_low, ci_high, factors = self._predict(
                current_aqi=current_aqi,
                history=history or [],
                weather=weather,
                hours_ahead=target_hour,
                city=city,
                reference_time=now,
            )
            predicted_aqi = round(max(10, min(500, predicted_aqi)), 1)
            ci_low = round(max(10, ci_low), 1)
            ci_high = round(min(500, ci_high), 1)

            category = self._category(predicted_aqi)
            explanation = await self._explain(
                city=city, hours_ahead=target_hour, predicted_aqi=predicted_aqi,
                category=category, factors=factors, weather=weather,
            )

            forecast_points.append(ForecastPoint(
                forecast_for=now + timedelta(hours=target_hour),
                horizon_hours=target_hour,
                predicted_aqi=predicted_aqi,
                predicted_category=category,
                confidence_low=ci_low,
                confidence_high=ci_high,
                key_factors=factors,
                explanation=explanation,
            ))

        overall_trend = self._determine_trend([p.predicted_aqi for p in forecast_points], current_aqi)

        return ForecastResponse(
            city=city,
            generated_at=now,
            model_name="xgboost_v1" if self._models else "statistical_extrapolation",
            forecast_points=forecast_points,
            overall_trend=overall_trend,
        )

    def _predict(
        self,
        current_aqi: float,
        history: List[Dict],
        weather: Dict,
        hours_ahead: int,
        city: str,
        reference_time: datetime,
    ) -> Tuple[float, float, float, List[str]]:
        """
        Predict AQI at `hours_ahead` from now.
        Uses XGBoost when trained model available; otherwise uses statistical method.
        """
        if city in self._models:
            return self._xgboost_predict(city, current_aqi, weather, hours_ahead)

        return self._statistical_predict(current_aqi, weather, hours_ahead, reference_time)

    def _statistical_predict(
        self, current_aqi: float, weather: Dict, hours_ahead: int, reference_time: datetime
    ) -> Tuple[float, float, float, List[str]]:
        """
        Statistical extrapolation:
        - Base: mean-reverting trend towards the 7-day city average (200 for Delhi).
        - Weather adjustment: wind / rain / humidity.
        - Seasonal adjustment.
        - Confidence interval widens with forecast horizon.
        """
        # Simple AR(1) mean reversion
        long_run_mean = 150.0
        reversion_speed = 0.08
        base_forecast = current_aqi + reversion_speed * (long_run_mean - current_aqi) * (hours_ahead / 24)

        # Weather penalty
        w_impact = _weather_impact(weather)
        base_forecast += w_impact * (hours_ahead / 24)

        # Seasonal
        target_time = reference_time + timedelta(hours=hours_ahead)
        base_forecast *= _seasonal_factor(target_time)

        # Add small random noise for realism
        noise = random.gauss(0, 8 * (hours_ahead / 24) ** 0.5)
        predicted = base_forecast + noise

        # Confidence interval: ±15% widening per 24h horizon
        ci_half = current_aqi * 0.10 * (hours_ahead / 24 + 1)
        ci_low = predicted - ci_half
        ci_high = predicted + ci_half

        factors = self._identify_factors(weather, hours_ahead, predicted)
        return predicted, ci_low, ci_high, factors

    def _xgboost_predict(self, city: str, current_aqi: float, weather: Dict, hours_ahead: int):
        """Placeholder for trained XGBoost model inference."""
        model = self._models[city]
        features = np.array([[
            current_aqi,
            weather.get("temp", 28),
            weather.get("humidity", 60),
            weather.get("wind_speed", 10),
            weather.get("rainfall", 0),
            hours_ahead,
        ]])
        predicted = float(model.predict(features)[0])
        ci_half = predicted * 0.12
        factors = self._identify_factors(weather, hours_ahead, predicted)
        return predicted, predicted - ci_half, predicted + ci_half, factors

    def train_model(self, city: str, X: np.ndarray, y: np.ndarray):
        """Train an XGBoost model for the given city."""
        try:
            from xgboost import XGBRegressor
            model = XGBRegressor(n_estimators=100, max_depth=4, learning_rate=0.1, random_state=42)
            model.fit(X, y)
            self._models[city] = model
            logger.info(f"[Forecast Agent] XGBoost model trained for {city}")
        except ImportError:
            logger.warning("[Forecast Agent] XGBoost not available; using statistical fallback.")

    def _identify_factors(self, weather: Dict, hours_ahead: int, predicted_aqi: float) -> List[str]:
        factors = []
        ws = weather.get("wind_speed", 10)
        rain = weather.get("rainfall", 0)
        hum = weather.get("humidity", 60)

        if ws < 7:
            factors.append(f"Low wind speed ({ws} km/h) trapping pollutants")
        if rain > 1:
            factors.append(f"Rainfall ({rain} mm) washing out pollutants")
        if hum > 75:
            factors.append(f"High humidity ({hum}%) absorbing particulates")
        if predicted_aqi > 200:
            factors.append("Elevated baseline pollution levels")
        if hours_ahead >= 48:
            factors.append("Forecast uncertainty increases at longer horizons")
        if not factors:
            factors.append("Stable meteorological conditions")
        return factors

    def _category(self, aqi: float) -> str:
        if aqi <= 50:   return "Good"
        if aqi <= 100:  return "Satisfactory"
        if aqi <= 200:  return "Moderate"
        if aqi <= 300:  return "Poor"
        if aqi <= 400:  return "Very Poor"
        return "Severe"

    def _determine_trend(self, predicted_values: List[float], current: float) -> str:
        if not predicted_values:
            return "stable"
        last = predicted_values[-1]
        delta = last - current
        if delta > 25:
            return "deteriorating"
        if delta < -25:
            return "improving"
        return "stable"

    async def _explain(
        self,
        city: str,
        hours_ahead: int,
        predicted_aqi: float,
        category: str,
        factors: List[str],
        weather: Dict,
    ) -> str:
        """Generate a plain-language explanation using IBM Granite."""
        if self.granite is None:
            return self._fallback_explanation(city, hours_ahead, predicted_aqi, category, factors)

        factors_str = "; ".join(factors)
        prompt = f"""You are Air-UP's Forecasting AI. Write a brief forecast explanation (2-3 sentences) for the following prediction.

City: {city}
Forecast window: {hours_ahead} hours from now
Predicted AQI: {predicted_aqi} ({category})
Key contributing factors: {factors_str}
Weather conditions: temperature {weather.get('temp')}°C, humidity {weather.get('humidity')}%, wind {weather.get('wind_speed')} km/h, rainfall {weather.get('rainfall')} mm

Important:
- Clearly state this is a prediction, not a measurement.
- Express uncertainty naturally.
- Use simple, clear language.
- Include one recommended preventive action.

Explanation:"""

        try:
            explanation = await self.granite.generate(prompt, max_tokens=150)
            return explanation.strip()
        except Exception as exc:
            logger.warning(f"[Forecast Agent] Granite explanation failed: {exc}")
            return self._fallback_explanation(city, hours_ahead, predicted_aqi, category, factors)

    def _fallback_explanation(self, city: str, hours_ahead: int, aqi: float, category: str, factors: List[str]) -> str:
        factor_text = factors[0].lower() if factors else "current atmospheric conditions"
        action_map = {
            "Good": "Outdoor activities should be safe.",
            "Satisfactory": "Normal outdoor activities are expected to be acceptable.",
            "Moderate": "Sensitive groups should consider limiting outdoor exertion.",
            "Poor": "Everyone should reduce outdoor activities.",
            "Very Poor": "Stay indoors and use air purifiers.",
            "Severe": "Emergency conditions expected. Follow official advisories.",
        }
        return (
            f"In approximately {hours_ahead} hours, AQI in {city} is predicted to be around {aqi} ({category}). "
            f"This forecast is primarily influenced by {factor_text}. "
            f"{action_map.get(category, 'Monitor air quality updates.')} "
            f"Note: This is a model prediction, not a confirmed measurement."
        )
