"""
IBM Granite Service
Calls IBM watsonx.ai REST API directly (works with any Python version).
Provides generate() and chat() interfaces with retry logic and fallback.
"""
from __future__ import annotations
import logging
import asyncio
from typing import Optional, List, Dict, Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings

logger = logging.getLogger(__name__)

# watsonx.ai REST endpoints
_GENERATE_URL = "{url}/ml/v1/text/generation?version=2023-05-29"
_IAM_TOKEN_URL = "https://iam.cloud.ibm.com/identity/token"


class GraniteService:
    """
    Interface to IBM Granite via watsonx.ai REST API.
    Uses httpx for async HTTP — works on any Python version.
    Automatically degrades gracefully when credentials are not configured.
    """

    def __init__(self):
        self._available = False
        self._iam_token: Optional[str] = None
        self._client = httpx.AsyncClient(timeout=30.0)
        self._init_check()

    def _init_check(self):
        if not settings.watsonx_api_key or settings.watsonx_api_key == "your-watsonx-api-key":
            logger.warning(
                "[Granite] watsonx credentials not configured. "
                "AI explanations will use built-in fallback text."
            )
            return
        if not settings.watsonx_project_id or settings.watsonx_project_id == "your-watsonx-project-id":
            logger.warning("[Granite] watsonx project ID not configured.")
            return
        self._available = True
        logger.info(f"[Granite] REST client ready. Model: {settings.granite_model_id}")

    @property
    def is_available(self) -> bool:
        return self._available

    async def _get_iam_token(self) -> str:
        """Exchange IBM Cloud API key for a short-lived IAM Bearer token."""
        resp = await self._client.post(
            _IAM_TOKEN_URL,
            data={
                "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
                "apikey": settings.watsonx_api_key,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        resp.raise_for_status()
        return resp.json()["access_token"]

    @retry(stop=stop_after_attempt(2), wait=wait_exponential(min=1, max=4))
    async def generate(self, prompt: str, max_tokens: int = 300) -> str:
        """
        Generate text from a prompt using IBM Granite via watsonx.ai REST API.
        Raises RuntimeError on failure — callers fall back to static text.
        """
        if not self._available:
            raise RuntimeError("Granite credentials not configured")

        # Get/refresh IAM token
        try:
            if not self._iam_token:
                self._iam_token = await self._get_iam_token()
        except Exception as exc:
            logger.error(f"[Granite] IAM token fetch failed: {exc}")
            raise RuntimeError(f"IAM auth failed: {exc}") from exc

        url = _GENERATE_URL.format(url=settings.watsonx_url)
        payload = {
            "model_id": settings.granite_model_id,
            "project_id": settings.watsonx_project_id,
            "input": prompt,
            "parameters": {
                "max_new_tokens": max_tokens,
                "temperature": 0.3,
                "top_p": 0.9,
                "repetition_penalty": 1.1,
                "stop_sequences": ["\n\n", "Human:", "User:"],
            },
        }

        try:
            resp = await self._client.post(
                url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {self._iam_token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            if resp.status_code == 401:
                # Token expired — refresh once
                self._iam_token = await self._get_iam_token()
                resp = await self._client.post(
                    url, json=payload,
                    headers={
                        "Authorization": f"Bearer {self._iam_token}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                )
            resp.raise_for_status()
            data = resp.json()
            generated = data["results"][0]["generated_text"]
            logger.info(f"[Granite] Generated {len(generated)} chars")
            return generated.strip()
        except Exception as exc:
            logger.error(f"[Granite] generate() failed: {exc}")
            self._iam_token = None  # force token refresh on next call
            raise

    async def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        max_tokens: int = 500,
    ) -> str:
        """
        Chat completion using Granite.
        Converts message list to a single prompt with role markers.
        """
        if not self._available:
            return ""

        # Build prompt from message history
        prompt_parts = []
        if system_prompt:
            prompt_parts.append(f"[System]\n{system_prompt}\n")

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                prompt_parts.append(f"Human: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")

        prompt_parts.append("Assistant:")
        full_prompt = "\n".join(prompt_parts)

        try:
            return await self.generate(full_prompt, max_tokens=max_tokens)
        except Exception as exc:
            logger.error(f"[Granite] chat() failed: {exc}")
            return ""

    def build_rag_prompt(
        self,
        question: str,
        context_chunks: List[str],
        aqi_context: Optional[Dict[str, Any]] = None,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build a structured RAG prompt for Granite."""
        context_text = "\n\n---\n\n".join(context_chunks[:5])  # top 5 chunks

        aqi_section = ""
        if aqi_context:
            aqi_section = f"""
Current Air Quality Context:
- City: {aqi_context.get('city', 'Unknown')}
- AQI: {aqi_context.get('aqi_value', 'Unknown')} ({aqi_context.get('aqi_category', 'Unknown')})
- PM2.5: {aqi_context.get('pm25', 'N/A')} µg/m³
- Last updated: {aqi_context.get('timestamp', 'Unknown')}
"""

        profile_section = ""
        if user_profile:
            profile_section = f"""
User Profile:
- Age group: {user_profile.get('age_group', 'adult')}
- Health conditions: {', '.join(user_profile.get('health_conditions', [])) or 'none reported'}
- Outdoor frequency: {user_profile.get('outdoor_frequency', 'sometimes')}
"""

        return f"""You are the AIR-UP AI Assistant, an expert in air quality and environmental health.
Answer the following question using ONLY the provided context and air quality data.
If the information is not available in the context, say so clearly.
Never invent AQI readings, government advisories, or medical advice.
Always recommend consulting healthcare professionals for medical decisions.
Keep answers concise, clear, and actionable.
{aqi_section}
{profile_section}
Knowledge Base Context:
{context_text}

Question: {question}

Answer (cite sources where available):"""
