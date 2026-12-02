"""
AGENT 4 – Community Action Agent
Converts environmental data into community-level insights, awareness campaigns,
and actionable recommendations for different stakeholder groups.
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from app.core.config import settings
from app.schemas.schemas import CommunityRecommendationsResponse

logger = logging.getLogger(__name__)

# ─── Awareness Campaign Templates ────────────────────────────────────────────

CAMPAIGN_TEMPLATES = {
    "Good": [
        "Celebrate clean air! Share today's air quality on social media to raise awareness.",
        "Today is a good day to plan community tree-planting activities.",
        "Host a 'Clean Air Walk' in your neighborhood today.",
    ],
    "Satisfactory": [
        "Air quality is acceptable — encourage sustainable commuting options today.",
        "Share tips on reducing vehicle idling in school zones.",
        "Organize a neighborhood carpooling initiative.",
    ],
    "Moderate": [
        "Share air quality alerts with vulnerable community members today.",
        "Encourage businesses to allow flexible work-from-home arrangements.",
        "Remind your community about no-burn regulations.",
        "Post AQI readings at community notice boards.",
    ],
    "Poor": [
        "Alert vulnerable residents — seniors, children, and those with respiratory conditions.",
        "Contact local schools to recommend indoor activities.",
        "Share official government health advisories through community channels.",
        "Coordinate with local authorities on pollution source identification.",
    ],
    "Very Poor": [
        "URGENT: Distribute health advisories to all community members immediately.",
        "Coordinate with schools for indoor-only schedules.",
        "Alert municipal authorities about deteriorating air quality.",
        "Organize free N95 mask distribution for vulnerable residents.",
        "Post emergency advisories on all community communication platforms.",
    ],
    "Severe": [
        "EMERGENCY: Issue community-wide health emergency notification.",
        "Coordinate with government emergency services.",
        "Activate community emergency response protocols.",
        "Provide real-time updates every hour through all available channels.",
        "Identify and assist vulnerable residents who need immediate support.",
    ],
}

HOTSPOT_INDICATORS = {
    "Delhi":    ["Anand Vihar", "Punjabi Bagh", "RK Puram", "Okhla Industrial Area", "Shadipur"],
    "Mumbai":   ["Mazgaon", "Chembur", "Malad", "Kandivali Industrial Area", "Deonar"],
    "Kolkata":  ["Rabindra Bharati", "Ghusuri", "Belur", "Howrah Industrial Belt"],
    "Chennai":  ["Manali Industrial Area", "Ambattur", "Perungudi"],
    "Bengaluru":["Peenya Industrial Area", "Silk Board Junction", "Yeshwanthpur"],
}

POLICY_SOURCES = [
    {
        "title": "WHO Global Air Quality Guidelines 2021",
        "url": "https://www.who.int/publications/i/item/9789240034228",
        "source": "World Health Organization",
        "year": 2021,
    },
    {
        "title": "CPCB National Air Quality Standards",
        "url": "https://cpcb.nic.in/air-quality-standard/",
        "source": "Central Pollution Control Board, India",
        "year": 2009,
    },
    {
        "title": "India National Clean Air Programme",
        "url": "https://cpcb.nic.in/national-clean-air-programme/",
        "source": "Ministry of Environment, Forest and Climate Change",
        "year": 2019,
    },
    {
        "title": "Graded Response Action Plan (GRAP) for Delhi",
        "url": "https://caqm.nic.in/index1.aspx?lsid=1&mid=1&slid=51&lid=51",
        "source": "Commission for Air Quality Management",
        "year": 2021,
    },
]


class CommunityActionAgent:
    """
    Generates community-level recommendations, awareness campaigns, and
    policy summaries. All policy references cite their original sources.
    """

    def __init__(self, granite_service=None):
        self.granite = granite_service

    async def get_community_recommendations(
        self,
        city: str,
        aqi_value: float,
        aqi_category: str,
        pollutants: Optional[Dict[str, Any]] = None,
    ) -> CommunityRecommendationsResponse:
        """Generate comprehensive community recommendations."""
        recs_by_role = self._get_role_recommendations(city, aqi_category)
        campaigns = CAMPAIGN_TEMPLATES.get(aqi_category, CAMPAIGN_TEMPLATES["Moderate"])
        hotspots = self._get_hotspots(city)

        # Enrich with Granite insights
        for role in ["municipal", "policymakers"]:
            enhanced = await self._enhance_with_granite(
                city=city, aqi_value=aqi_value, aqi_category=aqi_category,
                role=role, recommendations=recs_by_role.get(role, []),
            )
            if enhanced:
                recs_by_role[role] = enhanced

        return CommunityRecommendationsResponse(
            city=city,
            aqi_category=aqi_category,
            recommendations_by_role=recs_by_role,
            awareness_campaigns=campaigns,
            hotspots=hotspots,
            generated_at=datetime.now(timezone.utc),
        )

    def _get_role_recommendations(self, city: str, aqi_category: str) -> Dict[str, List[str]]:
        base = {
            "citizens": self._citizen_recs(aqi_category),
            "schools": self._school_recs(aqi_category),
            "businesses": self._business_recs(aqi_category),
            "municipal": self._municipal_recs(city, aqi_category),
            "policymakers": self._policy_recs(aqi_category),
        }
        return base

    def _citizen_recs(self, category: str) -> List[str]:
        base = [
            "Check air quality before outdoor activities at air-up.app or your local authority's portal.",
            "Use public transport, cycle, or carpool to reduce vehicle emissions.",
            "Avoid burning waste, leaves, or crop residue.",
            "Plant trees and shrubs around your home where possible.",
        ]
        if category in ("Moderate", "Poor", "Very Poor", "Severe"):
            base += [
                "Keep car windows up and recirculate air in heavy traffic.",
                "Avoid burning incense or candles indoors during high-pollution periods.",
            ]
        if category in ("Very Poor", "Severe"):
            base += [
                "Share air quality information with elderly neighbors and relatives.",
                "Stock up on N95 masks if you need to travel outdoors.",
            ]
        return base

    def _school_recs(self, category: str) -> List[str]:
        recs = [
            "Display current AQI on school notice boards and digital displays.",
            "Educate students about air pollution sources and health effects.",
            "Incorporate air quality monitoring into science curricula.",
        ]
        if category in ("Moderate",):
            recs += [
                "Modify outdoor PE schedules during morning pollution peaks.",
                "Brief students on checking AQI before outdoor sports.",
            ]
        elif category in ("Poor", "Very Poor", "Severe"):
            recs += [
                "Cancel or move all outdoor activities indoors.",
                "Consider requesting work-from-home arrangements from local authorities.",
                "Notify parents of elevated pollution levels and health precautions.",
                "Activate school emergency air-quality protocols.",
            ]
        return recs

    def _business_recs(self, category: str) -> List[str]:
        recs = [
            "Publish your organization's air quality action policy.",
            "Upgrade building HVAC systems to include HEPA-grade filtration.",
            "Encourage cycling to work and provide secure bicycle parking.",
        ]
        if category in ("Moderate", "Poor"):
            recs += [
                "Offer work-from-home options on poor air-quality days.",
                "Provide certified N95 masks to employees who must work outdoors.",
            ]
        elif category in ("Very Poor", "Severe"):
            recs += [
                "Mandate work-from-home for non-essential roles.",
                "Suspend or reduce industrial and construction activities.",
                "Issue internal health advisories to all employees.",
            ]
        return recs

    def _municipal_recs(self, city: str, category: str) -> List[str]:
        recs = [
            f"Increase air quality monitoring station density in {city}.",
            "Enforce anti-idling regulations at traffic junctions and bus terminals.",
            "Accelerate transition to electric public transit.",
        ]
        if category in ("Moderate", "Poor"):
            recs += [
                "Implement water sprinkler dust suppression on major roads.",
                "Issue public health advisories through official channels.",
                "Inspect and restrict high-emission industrial sources.",
            ]
        elif category in ("Very Poor", "Severe"):
            recs += [
                "Activate Graded Response Action Plan (GRAP) protocols.",
                "Issue an emergency public health advisory.",
                "Restrict private vehicle use through odd-even or similar schemes.",
                "Temporarily halt construction and demolition activities.",
                "Coordinate with neighboring municipalities on cross-boundary pollution.",
            ]
        return recs

    def _policy_recs(self, category: str) -> List[str]:
        recs = [
            "Review and strengthen National Ambient Air Quality Standards (NAAQS). [Source: CPCB]",
            "Fund research into cost-effective pollution abatement technologies.",
            "Establish legally binding city-level clean air action plans.",
        ]
        if category in ("Moderate", "Poor"):
            recs += [
                "Review industrial licensing requirements and emission limits.",
                "Invest in real-time air quality monitoring and public disclosure systems.",
            ]
        elif category in ("Very Poor", "Severe"):
            recs += [
                "Trigger emergency legislative powers for pollution control.",
                "Consider temporary restrictions on highly polluting industries.",
                "Accelerate national clean energy transition timeline.",
                "Mandate disclosure of corporate emissions data. [Source: MoEFCC]",
            ]
        return recs

    def _get_hotspots(self, city: str) -> List[Dict[str, Any]]:
        spots = HOTSPOT_INDICATORS.get(city, [])
        return [
            {
                "name": spot,
                "city": city,
                "type": "identified_pollution_area",
                "note": "Based on historical monitoring data. Attribution to specific sources requires detailed investigation.",
            }
            for spot in spots
        ]

    async def _enhance_with_granite(
        self,
        city: str,
        aqi_value: float,
        aqi_category: str,
        role: str,
        recommendations: List[str],
    ) -> Optional[List[str]]:
        """Use IBM Granite to generate or enhance role-specific recommendations."""
        if self.granite is None:
            return None

        recs_str = "\n".join(f"- {r}" for r in recommendations[:5])
        prompt = f"""You are Air-UP's Community Action AI. Review and enhance the following {role} recommendations for {city} where the current AQI is {aqi_value} ({aqi_category}).

Existing recommendations:
{recs_str}

Add 2-3 additional specific, actionable recommendations appropriate for {role} in an Indian city context. Each recommendation should be a single clear sentence. All policy recommendations must note their source where possible.

Do NOT include recommendations that:
- Cannot be verified
- Attribute pollution to unverified sources
- Promise guaranteed outcomes

Additional recommendations:"""

        try:
            response = await self.granite.generate(prompt, max_tokens=250)
            new_recs = [
                line.strip().lstrip("•-123456789. ")
                for line in response.strip().split("\n")
                if line.strip() and len(line.strip()) > 20
            ]
            return recommendations + new_recs[:3]
        except Exception as exc:
            logger.warning(f"[Community Agent] Granite enhancement failed: {exc}")
            return None

    def generate_report_summary(
        self, city: str, period_days: int, avg_aqi: float,
        worst_category: str, best_day: str, worst_day: str,
    ) -> Dict[str, Any]:
        """Generate a structured community report."""
        return {
            "city": city,
            "period_days": period_days,
            "statistics": {
                "average_aqi": round(avg_aqi, 1),
                "worst_category": worst_category,
                "best_day": best_day,
                "worst_day": worst_day,
            },
            "policy_references": POLICY_SOURCES,
            "community_actions": self._citizen_recs(worst_category),
            "disclaimer": (
                "This report is generated for informational purposes. "
                "Data sourced from government monitoring stations and third-party providers. "
                "All policy recommendations reference original source documents. "
                "Individual health decisions should be made in consultation with healthcare professionals."
            ),
        }
