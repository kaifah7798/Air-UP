"""
AGENT 1 – AQI Data Agent
Retrieves, normalizes, and validates air-quality measurements from multiple sources.
"""
from __future__ import annotations
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.schemas.schemas import (
    AQICurrentResponse, PollutantBreakdown, StationInfo,
    AQIHistoryPoint, AQIHistoryResponse, NearbyStation, AQINearbyResponse,
)

logger = logging.getLogger(__name__)

# ─── AQI category tables ──────────────────────────────────────────────────────

# NAQI (India) breakpoints
NAQI_BREAKPOINTS = [
    (0, 50, "Good"),
    (51, 100, "Satisfactory"),
    (101, 200, "Moderate"),
    (201, 300, "Poor"),
    (301, 400, "Very Poor"),
    (401, 500, "Severe"),
]

# US AQI breakpoints
US_AQI_BREAKPOINTS = [
    (0, 50, "Good"),
    (51, 100, "Moderate"),
    (101, 150, "Unhealthy for Sensitive Groups"),
    (151, 200, "Unhealthy"),
    (201, 300, "Very Unhealthy"),
    (301, 500, "Hazardous"),
]


def get_aqi_category(aqi: float, standard: str = "NAQI") -> str:
    breakpoints = NAQI_BREAKPOINTS if standard == "NAQI" else US_AQI_BREAKPOINTS
    for low, high, category in breakpoints:
        if low <= aqi <= high:
            return category
    return "Severe" if aqi > 400 else "Good"


def calculate_naqi(pollutants: Dict[str, Optional[float]]) -> Optional[float]:
    """
    Calculate sub-index for each available pollutant and return the max.
    Uses simplified linear interpolation between NAQI breakpoints.
    """
    # (pollutant_key, breakpoints list of (Cp_low, Cp_high, AQI_low, AQI_high))
    SUBINDEX_BREAKPOINTS: Dict[str, List] = {
        "pm25": [(0,30,0,50),(30,60,51,100),(60,90,101,200),(90,120,201,300),(120,250,301,400),(250,500,401,500)],
        "pm10": [(0,50,0,50),(50,100,51,100),(100,250,101,200),(250,350,201,300),(350,430,301,400),(430,600,401,500)],
        "no2":  [(0,40,0,50),(40,80,51,100),(80,180,101,200),(180,280,201,300),(280,400,301,400),(400,800,401,500)],
        "so2":  [(0,40,0,50),(40,80,51,100),(80,380,101,200),(380,800,201,300),(800,1600,301,400),(1600,2100,401,500)],
        "co":   [(0,1,0,50),(1,2,51,100),(2,10,101,200),(10,17,201,300),(17,34,301,400),(34,46,401,500)],
        "o3":   [(0,50,0,50),(50,100,51,100),(100,168,101,200),(168,208,201,300),(208,748,301,400),(748,1000,401,500)],
    }
    sub_indices = []
    for key, bps in SUBINDEX_BREAKPOINTS.items():
        val = pollutants.get(key)
        if val is None:
            continue
        for cp_lo, cp_hi, aqi_lo, aqi_hi in bps:
            if cp_lo <= val <= cp_hi:
                si = aqi_lo + (aqi_hi - aqi_lo) * (val - cp_lo) / (cp_hi - cp_lo)
                sub_indices.append(round(si, 1))
                break
    return max(sub_indices) if sub_indices else None


# ─── Mock Data ────────────────────────────────────────────────────────────────

MOCK_CITIES: Dict[str, Dict] = {
    "Delhi": {
        "aqi": 187, "pm25": 95.4, "pm10": 142.3, "no2": 48.2, "so2": 22.1,
        "co": 1.8, "o3": 35.6, "lat": 28.6139, "lon": 77.2090,
        "station": "ITO, New Delhi", "station_id": "mock-del-01",
    },
    "Mumbai": {
        "aqi": 112, "pm25": 55.1, "pm10": 88.4, "no2": 38.0, "so2": 14.3,
        "co": 1.1, "o3": 42.0, "lat": 19.0760, "lon": 72.8777,
        "station": "Bandra-Kurla Complex", "station_id": "mock-mum-01",
    },
    "Bengaluru": {
        "aqi": 85, "pm25": 38.2, "pm10": 61.0, "no2": 29.5, "so2": 9.8,
        "co": 0.9, "o3": 28.1, "lat": 12.9716, "lon": 77.5946,
        "station": "Silk Board, Bengaluru", "station_id": "mock-blr-01",
    },
    "Chennai": {
        "aqi": 94, "pm25": 42.0, "pm10": 70.5, "no2": 31.0, "so2": 11.2,
        "co": 1.0, "o3": 32.0, "lat": 13.0827, "lon": 80.2707,
        "station": "Alandur Bus Depot", "station_id": "mock-chn-01",
    },
    "Kolkata": {
        "aqi": 155, "pm25": 78.3, "pm10": 115.0, "no2": 44.0, "so2": 19.5,
        "co": 1.5, "o3": 29.4, "lat": 22.5726, "lon": 88.3639,
        "station": "Rabindra Bharati, Kolkata", "station_id": "mock-kol-01",
    },
}


def _get_mock_current(city: str) -> AQICurrentResponse:
    data = MOCK_CITIES.get(city, MOCK_CITIES["Delhi"])
    aqi_category = get_aqi_category(data["aqi"], "NAQI")
    now = datetime.now(timezone.utc)
    return AQICurrentResponse(
        aqi_value=data["aqi"],
        aqi_category=aqi_category,
        aqi_standard="NAQI",
        city=city,
        latitude=data["lat"],
        longitude=data["lon"],
        pollutants=PollutantBreakdown(
            pm25=data["pm25"], pm10=data["pm10"], no2=data["no2"],
            so2=data["so2"], co=data["co"], o3=data["o3"],
        ),
        station=StationInfo(
            station_id=data["station_id"],
            name=data["station"],
            latitude=data["lat"],
            longitude=data["lon"],
            source="mock",
        ),
        measurement_type="estimated",
        timestamp=now - timedelta(minutes=15),
        data_age_minutes=15.0,
        is_fresh=True,
        source="mock_data",
        disclaimer="[SIMULATED DATA] This is demonstration data, not a real measurement.",
    )


# ─── Live Data Fetchers ───────────────────────────────────────────────────────

class AQIDataAgent:
    """
    Retrieves, normalizes, and validates AQI data from multiple sources.
    Falls back to mock data when external APIs are unavailable.
    """

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)

    async def close(self):
        await self.client.aclose()

    # ── Public API ───────────────────────────────────────────────────────────

    async def get_current(self, city: str, lat: Optional[float] = None, lon: Optional[float] = None) -> AQICurrentResponse:
        """Main entry – try live sources in priority order, fall back to mock."""
        if settings.use_mock_data:
            logger.info(f"[AQI Agent] Mock mode – returning simulated data for {city}")
            return _get_mock_current(city)

        # Priority: WAQI > IQAir > OpenAQ
        for fetcher in [self._fetch_waqi, self._fetch_iqair, self._fetch_openaq]:
            try:
                result = await fetcher(city=city, lat=lat, lon=lon)
                if result:
                    return result
            except Exception as exc:
                logger.warning(f"[AQI Agent] Source failed: {exc}")

        # All live sources failed
        logger.warning(f"[AQI Agent] All live sources unavailable for {city}. Using mock.")
        result = _get_mock_current(city)
        result.source = "mock_fallback"
        result.disclaimer = "[DATA UNAVAILABLE] Live data could not be retrieved. Showing simulated values."
        return result

    async def get_history(self, city: str, hours: int = 48) -> AQIHistoryResponse:
        """Retrieve historical AQI readings."""
        if settings.use_mock_data:
            return self._mock_history(city, hours)
        try:
            return await self._fetch_openaq_history(city, hours)
        except Exception as exc:
            logger.warning(f"[AQI Agent] History fetch failed: {exc}")
            return self._mock_history(city, hours)

    async def get_nearby_stations(self, lat: float, lon: float, radius_km: float = 25.0) -> AQINearbyResponse:
        """Find monitoring stations near a coordinate."""
        if settings.use_mock_data:
            return self._mock_nearby(lat, lon)
        try:
            return await self._fetch_openaq_nearby(lat, lon, radius_km)
        except Exception as exc:
            logger.warning(f"[AQI Agent] Nearby stations fetch failed: {exc}")
            return self._mock_nearby(lat, lon)

    # ── WAQI Fetcher ─────────────────────────────────────────────────────────

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
    async def _fetch_waqi(self, city: str, lat=None, lon=None, **_) -> Optional[AQICurrentResponse]:
        if not settings.waqi_token:
            return None
        url = f"{settings.waqi_base_url}/feed/{city}/?token={settings.waqi_token}"
        resp = await self.client.get(url)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "ok":
            return None
        d = data["data"]
        iaqi = d.get("iaqi", {})

        def _v(key): return iaqi.get(key, {}).get("v")

        aqi_val = float(d.get("aqi", 0))
        pollutants = {
            "pm25": _v("pm25"), "pm10": _v("pm10"), "no2": _v("no2"),
            "so2": _v("so2"), "co": _v("co"), "o3": _v("o3"),
        }
        city_obj = d.get("city", {})
        geo = city_obj.get("geo", [None, None])
        ts_str = d.get("time", {}).get("iso")
        ts = datetime.fromisoformat(ts_str) if ts_str else datetime.now(timezone.utc)
        age = (datetime.now(timezone.utc) - ts.replace(tzinfo=timezone.utc)).total_seconds() / 60

        return AQICurrentResponse(
            aqi_value=aqi_val,
            aqi_category=get_aqi_category(aqi_val, "NAQI"),
            aqi_standard="NAQI",
            city=city,
            latitude=geo[0], longitude=geo[1],
            pollutants=PollutantBreakdown(**pollutants),
            station=StationInfo(
                station_id=str(d.get("idx", "waqi")),
                name=city_obj.get("name", city),
                latitude=geo[0], longitude=geo[1],
                source="waqi",
            ),
            measurement_type="measured",
            timestamp=ts,
            data_age_minutes=age,
            is_fresh=age < 90,
            source="waqi",
        )

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
    async def _fetch_iqair(self, city: str, **_) -> Optional[AQICurrentResponse]:
        if not settings.iqair_api_key:
            return None
        url = f"{settings.iqair_base_url}/city"
        params = {"city": city, "country": "India", "key": settings.iqair_api_key}
        resp = await self.client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "success":
            return None
        d = data["data"]
        pollution = d["current"]["pollution"]
        aqi_val = float(pollution.get("aqius", 0))
        pm25_val = pollution.get("p2", {}).get("conc")
        pm10_val = pollution.get("p1", {}).get("conc")
        coords = d.get("location", {}).get("coordinates", [None, None])
        ts = datetime.fromisoformat(pollution.get("ts", datetime.now(timezone.utc).isoformat()))
        age = (datetime.now(timezone.utc) - ts.replace(tzinfo=timezone.utc)).total_seconds() / 60

        return AQICurrentResponse(
            aqi_value=aqi_val,
            aqi_category=get_aqi_category(aqi_val, "AQI_US"),
            aqi_standard="AQI_US",
            city=city,
            latitude=coords[1], longitude=coords[0],
            pollutants=PollutantBreakdown(pm25=pm25_val, pm10=pm10_val),
            station=StationInfo(
                station_id=f"iqair-{city.lower()}",
                name=f"{city} (IQAir)",
                latitude=coords[1], longitude=coords[0],
                source="iqair",
            ),
            measurement_type="measured",
            timestamp=ts,
            data_age_minutes=age,
            is_fresh=age < 90,
            source="iqair",
        )

    async def _fetch_openaq(self, city: str, **_) -> Optional[AQICurrentResponse]:
        if not settings.openaq_api_key:
            return None
        url = f"{settings.openaq_base_url}/locations"
        headers = {"X-API-Key": settings.openaq_api_key}
        params = {"city": city, "limit": 1, "order_by": "lastUpdated", "sort": "desc"}
        resp = await self.client.get(url, headers=headers, params=params)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results", [])
        if not results:
            return None
        loc = results[0]
        lat = loc.get("coordinates", {}).get("latitude")
        lon = loc.get("coordinates", {}).get("longitude")
        pollutants: Dict[str, Optional[float]] = {}
        for param in loc.get("parameters", []):
            name = param.get("parameter", "").lower()
            val = param.get("lastValue")
            if name in ("pm25", "pm10", "no2", "so2", "co", "o3"):
                pollutants[name] = val
        aqi_val = calculate_naqi(pollutants) or 0.0
        return AQICurrentResponse(
            aqi_value=aqi_val,
            aqi_category=get_aqi_category(aqi_val, "NAQI"),
            aqi_standard="NAQI",
            city=city, latitude=lat, longitude=lon,
            pollutants=PollutantBreakdown(**pollutants),
            station=StationInfo(
                station_id=str(loc.get("id", "openaq")),
                name=loc.get("name", city),
                latitude=lat, longitude=lon,
                source="openaq",
            ),
            measurement_type="calculated",
            timestamp=datetime.now(timezone.utc),
            data_age_minutes=0,
            is_fresh=True,
            source="openaq",
        )

    async def _fetch_openaq_history(self, city: str, hours: int) -> AQIHistoryResponse:
        if not settings.openaq_api_key:
            return self._mock_history(city, hours)
        url = f"{settings.openaq_base_url}/measurements"
        headers = {"X-API-Key": settings.openaq_api_key}
        end = datetime.now(timezone.utc)
        start = end - timedelta(hours=hours)
        params = {"city": city, "date_from": start.isoformat(), "date_to": end.isoformat(), "limit": 500}
        resp = await self.client.get(url, headers=headers, params=params)
        resp.raise_for_status()
        data = resp.json()
        # Group by hour and aggregate
        from collections import defaultdict
        hourly: Dict[str, Dict] = defaultdict(lambda: {"values": [], "pm25": [], "pm10": []})
        for m in data.get("results", []):
            dt = datetime.fromisoformat(m["date"]["utc"].replace("Z", "+00:00"))
            key = dt.strftime("%Y-%m-%dT%H:00:00+00:00")
            param = m.get("parameter", "")
            val = m.get("value", 0)
            if param == "pm25":
                hourly[key]["pm25"].append(val)
            elif param == "pm10":
                hourly[key]["pm10"].append(val)
        points = []
        for ts_str in sorted(hourly.keys()):
            d = hourly[ts_str]
            pm25 = sum(d["pm25"]) / len(d["pm25"]) if d["pm25"] else None
            pm10 = sum(d["pm10"]) / len(d["pm10"]) if d["pm10"] else None
            pollutants_dict = {"pm25": pm25, "pm10": pm10}
            aqi = calculate_naqi(pollutants_dict) or 0.0
            points.append(AQIHistoryPoint(
                timestamp=datetime.fromisoformat(ts_str),
                aqi_value=aqi,
                aqi_category=get_aqi_category(aqi),
                pm25=pm25, pm10=pm10,
            ))
        return AQIHistoryResponse(city=city, history=points, period_hours=hours)

    async def _fetch_openaq_nearby(self, lat: float, lon: float, radius_km: float) -> AQINearbyResponse:
        import math
        if not settings.openaq_api_key:
            return self._mock_nearby(lat, lon)
        url = f"{settings.openaq_base_url}/locations"
        headers = {"X-API-Key": settings.openaq_api_key}
        params = {"coordinates": f"{lat},{lon}", "radius": int(radius_km * 1000), "limit": 10}
        resp = await self.client.get(url, headers=headers, params=params)
        resp.raise_for_status()
        data = resp.json()
        stations = []
        for loc in data.get("results", []):
            coords = loc.get("coordinates", {})
            slat, slon = coords.get("latitude"), coords.get("longitude")
            dist = math.sqrt((lat - slat) ** 2 + (lon - slon) ** 2) * 111 if slat and slon else 0
            stations.append(NearbyStation(
                station=StationInfo(
                    station_id=str(loc.get("id")),
                    name=loc.get("name"),
                    latitude=slat, longitude=slon,
                    source="openaq",
                ),
                aqi_value=None, aqi_category=None,
                distance_km=round(dist, 2),
                timestamp=None,
            ))
        return AQINearbyResponse(city="nearby", latitude=lat, longitude=lon, stations=stations)

    # ── Mock Helpers ─────────────────────────────────────────────────────────

    def _mock_history(self, city: str, hours: int) -> AQIHistoryResponse:
        import random
        base_data = MOCK_CITIES.get(city, MOCK_CITIES["Delhi"])
        base_aqi = base_data["aqi"]
        now = datetime.now(timezone.utc)
        points = []
        for h in range(hours, 0, -1):
            noise = random.uniform(-25, 25)
            aqi = max(10, min(500, base_aqi + noise))
            ts = now - timedelta(hours=h)
            points.append(AQIHistoryPoint(
                timestamp=ts,
                aqi_value=round(aqi, 1),
                aqi_category=get_aqi_category(aqi),
                pm25=round(aqi * 0.5 + random.uniform(-5, 5), 1),
                pm10=round(aqi * 0.75 + random.uniform(-8, 8), 1),
            ))
        return AQIHistoryResponse(city=city, history=points, period_hours=hours)

    def _mock_nearby(self, lat: float, lon: float) -> AQINearbyResponse:
        import random
        stations = []
        for i in range(5):
            dlat = random.uniform(-0.1, 0.1)
            dlon = random.uniform(-0.1, 0.1)
            dist = round((dlat**2 + dlon**2) ** 0.5 * 111, 2)
            aqi = random.randint(50, 300)
            stations.append(NearbyStation(
                station=StationInfo(
                    station_id=f"mock-{i}",
                    name=f"Station {i+1} (Simulated)",
                    latitude=lat + dlat,
                    longitude=lon + dlon,
                    source="mock",
                ),
                aqi_value=float(aqi),
                aqi_category=get_aqi_category(aqi),
                distance_km=dist,
                timestamp=datetime.now(timezone.utc),
            ))
        stations.sort(key=lambda s: s.distance_km)
        return AQINearbyResponse(city="nearby", latitude=lat, longitude=lon, stations=stations)
