"""
AGENT 2 – Health Advisory Agent
Translates air-quality data into personalized, evidence-based health recommendations
using IBM Granite. Never diagnoses or prescribes treatment.
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from app.core.config import settings
from app.schemas.schemas import DailyRecommendationsResponse, DailyAction

logger = logging.getLogger(__name__)

# ─── Static evidence-based recommendation tables ──────────────────────────────
# Organized by AQI category → age_group → list of actions
STATIC_RECOMMENDATIONS: Dict[str, Dict[str, List[str]]] = {
    "Good": {
        "all": [
            "Air quality is satisfactory. Outdoor activities are safe for most people.",
            "Enjoy outdoor recreation without restrictions.",
            "Natural ventilation is fine — open windows if comfortable.",
        ],
        "child": ["Children can participate in outdoor sports and activities freely."],
        "senior": ["Older adults may enjoy light outdoor walks without concern."],
        "respiratory": ["People with respiratory sensitivities can generally be active outdoors."],
    },
    "Satisfactory": {
        "all": [
            "Air quality is acceptable. Most people can engage in outdoor activities.",
            "Unusually sensitive individuals may experience minor discomfort.",
        ],
        "child": ["Children may play outdoors. Monitor for unusual discomfort."],
        "senior": ["Older adults should proceed normally but watch for symptoms."],
        "respiratory": ["Those with asthma or COPD should keep reliever medication accessible."],
    },
    "Moderate": {
        "all": [
            "Air quality is at a moderate level. Sensitive groups should limit prolonged outdoor exertion.",
            "Consider reducing strenuous outdoor activity duration.",
            "Keep windows closed during peak pollution hours (morning and evening).",
            "Stay hydrated and monitor local air quality updates.",
        ],
        "child": ["Limit outdoor vigorous play. Indoor activities are preferable."],
        "senior": ["Avoid prolonged outdoor exertion. Take rest breaks if outdoors."],
        "respiratory": [
            "People with asthma or heart conditions should limit outdoor activity.",
            "Have reliever inhalers readily available.",
            "Consider wearing a certified N95 or FFP2 mask if outdoor exposure is necessary.",
        ],
        "outdoor_worker": [
            "Take regular indoor breaks during your shift.",
            "Consider a certified particulate respirator (N95 or higher).",
        ],
    },
    "Poor": {
        "all": [
            "Air quality is poor. Everyone should reduce outdoor activity.",
            "Avoid outdoor exercise. Walk briskly indoors or use an indoor gym.",
            "Keep all windows and doors closed.",
            "Run air purifiers with HEPA filters indoors if available.",
            "Stay well hydrated.",
        ],
        "child": [
            "Keep children indoors. Cancel outdoor sports and games.",
            "If school travel is unavoidable, use a certified N95 mask.",
        ],
        "senior": [
            "Older adults should remain indoors as much as possible.",
            "Avoid outdoor exposure entirely during peak morning and evening hours.",
        ],
        "respiratory": [
            "High risk. Remain indoors as much as possible.",
            "Use prescribed medications as directed by your doctor.",
            "Seek medical advice if breathing difficulties worsen.",
            "A certified N95 or FFP2 mask is strongly recommended for any outdoor exposure.",
        ],
        "outdoor_worker": [
            "Wear a certified N95 or higher respirator at all times outdoors.",
            "Request reduced outdoor duties if possible.",
            "Report any breathing discomfort to a supervisor immediately.",
        ],
    },
    "Very Poor": {
        "all": [
            "Air quality is very poor. Stay indoors as much as possible.",
            "Avoid all outdoor physical activity.",
            "Keep windows, doors, and ventilation openings closed.",
            "Use HEPA air purifiers in living and sleeping areas.",
            "Avoid cooking with smoke or burning materials indoors.",
        ],
        "child": [
            "Keep children strictly indoors.",
            "Contact school authorities about indoor-only activities.",
        ],
        "senior": [
            "Do not go outdoors. Arrange for essential needs to be delivered.",
            "Monitor for symptoms such as shortness of breath or chest tightness.",
            "Contact a healthcare provider if symptoms appear.",
        ],
        "respiratory": [
            "Critical risk. Remain indoors at all times.",
            "Follow your prescribed action plan for high-pollution days.",
            "Contact your doctor for guidance.",
            "If outdoors is unavoidable, wear a certified N95 or FFP2 respirator correctly.",
        ],
        "outdoor_worker": [
            "If outdoor work is unavoidable, wear a certified N95 respirator consistently.",
            "Limit outdoor exposure to essential tasks only.",
            "Employers should consider temporarily reassigning affected workers.",
        ],
    },
    "Severe": {
        "all": [
            "Air quality is at a hazardous level. This is a health emergency for everyone.",
            "Do not go outdoors under any circumstances unless essential.",
            "Seal gaps in windows and doors if possible.",
            "Use HEPA air purifiers continuously.",
            "Follow official government emergency advisories.",
        ],
        "child": [
            "Keep children strictly indoors. Cancel all outdoor activities.",
            "Contact authorities about school closures.",
        ],
        "senior": [
            "Strictly remain indoors.",
            "Seek medical attention immediately if breathing difficulties develop.",
        ],
        "respiratory": [
            "Hazardous risk. Do not leave home.",
            "Have emergency medication readily available.",
            "Contact your healthcare provider immediately if symptoms worsen.",
            "If emergency outdoor travel is unavoidable, use a correctly fitted N95 respirator.",
        ],
        "outdoor_worker": [
            "Emergency protocols apply.",
            "All non-essential outdoor work should be suspended.",
            "If outdoor presence is unavoidable, use the highest certified respirator available.",
            "Workers should be medically monitored.",
        ],
    },
}

MORNING_ACTIONS = {
    "Good": "Check today's air quality — it's a great day to be outdoors.",
    "Satisfactory": "Air quality is acceptable. Light outdoor activities are fine.",
    "Moderate": "Check air quality before outdoor plans. Sensitive groups should limit exertion.",
    "Poor": "Air quality is poor this morning. Consider indoor alternatives to outdoor exercise.",
    "Very Poor": "Very poor air quality. Stay indoors and keep windows closed.",
    "Severe": "SEVERE air quality. Do not go outdoors. Follow emergency advisories.",
}

AFTERNOON_ACTIONS = {
    "Good": "Afternoon air quality is good. Enjoy outdoor activities.",
    "Satisfactory": "Afternoon is acceptable for outdoor activity.",
    "Moderate": "Avoid strenuous outdoor activity during peak afternoon hours.",
    "Poor": "Remain indoors during the afternoon peak. Run air purifiers.",
    "Very Poor": "Avoid all outdoor exposure this afternoon.",
    "Severe": "Remain strictly indoors. This is a health emergency.",
}

EVENING_ACTIONS = {
    "Good": "Air quality is good this evening. Outdoor walks are safe.",
    "Satisfactory": "Light evening walks are fine.",
    "Moderate": "Limit evening outdoor exposure. Close windows if pollution rises.",
    "Poor": "Keep windows closed this evening. Avoid outdoor activity.",
    "Very Poor": "Stay indoors this evening. Use air purifiers.",
    "Severe": "Do not open windows or doors. Follow official guidance.",
}


class HealthAdvisoryAgent:
    """
    Generates personalized health recommendations combining evidence-based
    static rules with IBM Granite LLM-generated explanations.
    """

    def __init__(self, granite_service=None):
        self.granite = granite_service

    async def get_recommendations(
        self,
        city: str,
        aqi_value: float,
        aqi_category: str,
        age_group: str = "adult",
        health_conditions: Optional[List[str]] = None,
        outdoor_frequency: str = "sometimes",
        pm25: Optional[float] = None,
        pm10: Optional[float] = None,
    ) -> DailyRecommendationsResponse:
        """Generate personalized daily recommendations."""
        health_conditions = health_conditions or []
        category = aqi_category

        # Gather applicable recommendations
        recs = list(STATIC_RECOMMENDATIONS.get(category, STATIC_RECOMMENDATIONS["Moderate"]).get("all", []))

        age_key = self._map_age_group(age_group)
        recs += STATIC_RECOMMENDATIONS.get(category, {}).get(age_key, [])

        if any(c in health_conditions for c in ["asthma", "copd", "heart_disease", "respiratory"]):
            recs += STATIC_RECOMMENDATIONS.get(category, {}).get("respiratory", [])

        if outdoor_frequency == "daily" and "outdoor_worker" in STATIC_RECOMMENDATIONS.get(category, {}):
            recs += STATIC_RECOMMENDATIONS.get(category, {}).get("outdoor_worker", [])

        # Remove duplicates while preserving order
        seen = set()
        unique_recs = []
        for r in recs:
            if r not in seen:
                seen.add(r)
                unique_recs.append(r)

        # Build daily actions
        actions = self._build_daily_actions(category, unique_recs)

        # Get AI-generated summary from Granite
        summary = await self._generate_granite_summary(
            city=city, aqi_value=aqi_value, category=category,
            age_group=age_group, health_conditions=health_conditions,
            recommendations=unique_recs[:5],
        )

        outdoor_safe = category in ("Good", "Satisfactory")
        wear_mask = category in ("Poor", "Very Poor", "Severe")

        return DailyRecommendationsResponse(
            city=city,
            aqi_value=aqi_value,
            aqi_category=category,
            age_group=age_group,
            health_conditions=health_conditions,
            summary=summary,
            actions=actions,
            outdoor_safe=outdoor_safe,
            wear_mask=wear_mask,
            generated_at=datetime.now(timezone.utc),
        )

    def _map_age_group(self, age_group: str) -> str:
        mapping = {"child": "child", "teen": "child", "adult": "all", "senior": "senior"}
        return mapping.get(age_group, "all")

    def _build_daily_actions(self, category: str, recs: List[str]) -> List[DailyAction]:
        priority = {
            "Good": "low", "Satisfactory": "low", "Moderate": "medium",
            "Poor": "high", "Very Poor": "high", "Severe": "high",
        }.get(category, "medium")

        actions = [
            DailyAction(
                time_of_day="morning",
                action=MORNING_ACTIONS.get(category, "Check air quality before going outside."),
                priority=priority,
                rationale=f"AQI category is {category}.",
            ),
            DailyAction(
                time_of_day="afternoon",
                action=AFTERNOON_ACTIONS.get(category, "Monitor air quality conditions."),
                priority=priority,
                rationale="Afternoon often has peak pollution.",
            ),
            DailyAction(
                time_of_day="evening",
                action=EVENING_ACTIONS.get(category, "Check evening forecast before outdoor activities."),
                priority=priority,
                rationale="Evening conditions may differ from the morning.",
            ),
        ]

        # Add specific recommendations as mid-day actions
        for i, rec in enumerate(recs[:4]):
            actions.append(DailyAction(
                time_of_day="afternoon",
                action=rec,
                priority=priority,
                rationale=None,
            ))

        return actions

    async def _generate_granite_summary(
        self,
        city: str,
        aqi_value: float,
        category: str,
        age_group: str,
        health_conditions: List[str],
        recommendations: List[str],
    ) -> str:
        """Generate a friendly natural-language summary using IBM Granite."""
        if self.granite is None:
            return self._fallback_summary(city, aqi_value, category, age_group)

        conditions_str = ", ".join(health_conditions) if health_conditions else "none"
        recs_str = "\n".join(f"- {r}" for r in recommendations)

        prompt = f"""You are Air-UP's Health Advisory AI. Generate a brief, friendly, plain-language health summary (3-4 sentences) for a {age_group} in {city} where the current AQI is {aqi_value} ({category}).

Health conditions: {conditions_str}

Key recommendations:
{recs_str}

Important rules:
- Do NOT diagnose diseases or prescribe treatment.
- Do NOT guarantee protection from any device or action.
- Always recommend consulting a doctor for medical decisions.
- Keep language simple and empathetic.
- Mention uncertainty when relevant.

Summary:"""

        try:
            summary = await self.granite.generate(prompt, max_tokens=200)
            return summary.strip()
        except Exception as exc:
            logger.warning(f"[Health Agent] Granite generation failed: {exc}")
            return self._fallback_summary(city, aqi_value, category, age_group)

    def _fallback_summary(self, city: str, aqi_value: float, category: str, age_group: str) -> str:
        messages = {
            "Good": f"Air quality in {city} is good today (AQI {aqi_value}). It's a great day for outdoor activities. Most people can enjoy normal activities without restriction.",
            "Satisfactory": f"Air quality in {city} is satisfactory today (AQI {aqi_value}). Most people can go about their normal activities. Unusually sensitive individuals may experience minor discomfort.",
            "Moderate": f"Air quality in {city} is at a moderate level today (AQI {aqi_value}). Sensitive groups including {age_group}s with respiratory conditions should consider reducing outdoor exertion. Most healthy adults can continue with normal activities.",
            "Poor": f"Air quality in {city} is poor today (AQI {aqi_value}). Everyone should reduce outdoor activities. Sensitive groups, children, and the elderly should stay indoors where possible.",
            "Very Poor": f"Air quality in {city} is very poor today (AQI {aqi_value}). Stay indoors as much as possible, keep windows closed, and use air purifiers if available. This is especially important for {age_group}s.",
            "Severe": f"Air quality in {city} has reached a severe level (AQI {aqi_value}). This is a health emergency. Do not go outdoors. Follow official advisories and seek medical attention if breathing difficulties develop.",
        }
        return messages.get(category, f"Current AQI in {city} is {aqi_value} ({category}). Follow local health authority guidance.")

    def get_community_recommendations(self, city: str, aqi_category: str) -> Dict[str, List[str]]:
        """Return community-level recommendations by role."""
        base = {
            "citizens": [
                "Use public transportation or carpool to reduce vehicle emissions.",
                "Avoid burning waste or leaves outdoors.",
                "Plant trees and maintain green spaces in your neighborhood.",
                f"Support clean air initiatives in {city}.",
            ],
            "schools": [
                "Monitor AQI daily before scheduling outdoor activities.",
                "Create indoor exercise alternatives for high-pollution days.",
                "Educate students about air quality and its health effects.",
                "Consider AQI in school schedule planning.",
            ],
            "businesses": [
                "Encourage remote work on severe air-quality days.",
                "Maintain and upgrade HVAC air filtration systems.",
                "Reduce fleet emissions through route optimization.",
                "Report industrial emissions to relevant authorities.",
            ],
            "municipal": [
                "Increase frequency of road-sweeping and dust suppression.",
                "Enforce anti-burning regulations during high-pollution periods.",
                "Expand public transportation and cycling infrastructure.",
                "Install additional air-quality monitoring stations.",
                "Issue public advisories when AQI exceeds threshold levels.",
            ],
            "policymakers": [
                "Review and strengthen vehicle emission standards.",
                "Invest in renewable energy to reduce fossil fuel combustion.",
                "Establish and enforce industrial emission limits.",
                "Fund air-quality monitoring infrastructure expansion.",
                "Develop long-term clean air action plans with measurable targets.",
            ],
        }

        if aqi_category in ("Severe", "Very Poor"):
            base["municipal"].insert(0, "Consider issuing a public health emergency advisory.")
            base["policymakers"].insert(0, "Activate emergency pollution response protocols.")

        return base
