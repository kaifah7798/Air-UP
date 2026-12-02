"""
RAG Pipeline – Retrieval-Augmented Generation
Manages document ingestion, chunking, embedding, and vector retrieval
for IBM Granite. Uses ChromaDB as the vector store.
"""
from __future__ import annotations
import hashlib
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Tuple

from app.core.config import settings

logger = logging.getLogger(__name__)

# ─── Seed Knowledge Base ──────────────────────────────────────────────────────
# Built-in knowledge chunks to bootstrap the system when no documents are loaded.
SEED_KNOWLEDGE: List[Dict[str, Any]] = [
    {
        "id": "who-pm25-guideline",
        "text": (
            "WHO Global Air Quality Guidelines 2021: The recommended annual mean concentration of PM2.5 "
            "is 5 µg/m³, and the 24-hour mean should not exceed 15 µg/m³ (99th percentile). "
            "For PM10, the annual mean guideline is 15 µg/m³ and the 24-hour mean is 45 µg/m³."
        ),
        "source_name": "WHO Global Air Quality Guidelines 2021",
        "source_url": "https://www.who.int/publications/i/item/9789240034228",
        "document_type": "guideline",
        "published_date": "2021-09-22",
    },
    {
        "id": "cpcb-naqi-standard",
        "text": (
            "CPCB National Ambient Air Quality Standards (India): "
            "PM2.5 annual standard is 40 µg/m³ and 24-hour standard is 60 µg/m³. "
            "PM10 annual standard is 60 µg/m³ and 24-hour standard is 100 µg/m³. "
            "NO2 annual standard is 40 µg/m³. "
            "The National AQI (NAQI) uses a 0-500 scale with six categories: "
            "Good (0-50), Satisfactory (51-100), Moderate (101-200), Poor (201-300), "
            "Very Poor (301-400), and Severe (401+)."
        ),
        "source_name": "CPCB National Ambient Air Quality Standards",
        "source_url": "https://cpcb.nic.in/air-quality-standard/",
        "document_type": "standard",
        "published_date": "2009-11-16",
    },
    {
        "id": "pm25-health-effects",
        "text": (
            "PM2.5 (particles smaller than 2.5 micrometres) can penetrate deep into the lungs and "
            "enter the bloodstream. Short-term exposure is linked to respiratory symptoms, aggravated "
            "asthma, and cardiovascular effects. Long-term exposure increases the risk of heart disease, "
            "lung cancer, and reduced lung function. Children, the elderly, and people with pre-existing "
            "heart and lung conditions are most vulnerable."
        ),
        "source_name": "WHO Fact Sheet on Ambient Air Pollution",
        "source_url": "https://www.who.int/news-room/fact-sheets/detail/ambient-(outdoor)-air-quality-and-health",
        "document_type": "research",
        "published_date": "2022-04-01",
    },
    {
        "id": "n95-mask-effectiveness",
        "text": (
            "N95 respirators (or FFP2 in Europe) filter at least 95% of airborne particles when "
            "properly fitted. They must be NIOSH-certified (US) or BIS-certified (India) to be effective. "
            "Surgical masks offer much lower protection against fine particulates. "
            "Proper fit, covering both nose and mouth without gaps, is essential for effectiveness. "
            "Masks do not eliminate exposure; they reduce it. People with breathing difficulties should "
            "consult a doctor before using an N95 respirator."
        ),
        "source_name": "CDC - N95 Respirators and Surgical Masks",
        "source_url": "https://www.cdc.gov/niosh/topics/emres/pandemic.html",
        "document_type": "guideline",
        "published_date": "2020-10-14",
    },
    {
        "id": "air-purifier-guidance",
        "text": (
            "Indoor HEPA (High Efficiency Particulate Air) purifiers can reduce indoor particulate "
            "concentrations significantly when properly sized and maintained. HEPA filters capture "
            "99.97% of particles 0.3 µm or larger. Portable units should be sized for the room area. "
            "Air purifiers do not eliminate all pollutants — gaseous pollutants like NO2 and CO require "
            "activated carbon filters. Regular filter replacement is essential for effectiveness."
        ),
        "source_name": "EPA Guide to Air Purifiers in the Home",
        "source_url": "https://www.epa.gov/indoor-air-quality-iaq/air-purifiers-home",
        "document_type": "guideline",
        "published_date": "2023-01-01",
    },
    {
        "id": "india-ncap-overview",
        "text": (
            "India's National Clean Air Programme (NCAP) was launched in 2019 with the goal of "
            "achieving a 20-30% reduction in PM2.5 and PM10 concentrations by 2024 compared to 2017 levels. "
            "The programme targets 102 non-attainment cities that consistently exceed NAQS. "
            "It includes expansion of the air quality monitoring network, city-specific action plans, "
            "and increased public awareness. The target was revised to 40% reduction by 2026."
        ),
        "source_name": "Ministry of Environment, Forest and Climate Change – NCAP",
        "source_url": "https://cpcb.nic.in/national-clean-air-programme/",
        "document_type": "advisory",
        "published_date": "2019-01-10",
    },
    {
        "id": "vehicle-emissions-india",
        "text": (
            "Road transport is a major contributor to urban air pollution in India, contributing "
            "significant proportions of PM2.5, NOx, and CO emissions. Bharat Stage VI (BS-VI) emission "
            "standards, introduced in April 2020, have significantly reduced permissible vehicle emissions "
            "compared to BS-IV. Switching from private vehicle use to public transport, cycling, or "
            "carpooling can meaningfully reduce personal contribution to urban air pollution."
        ),
        "source_name": "CPCB - Source Apportionment Studies",
        "source_url": "https://cpcb.nic.in/",
        "document_type": "research",
        "published_date": "2021-03-15",
    },
    {
        "id": "wood-burning-indoor",
        "text": (
            "Indoor burning of biomass, wood, coal, or waste for cooking or heating is a major "
            "source of household air pollution. It produces PM2.5, CO, and volatile organic compounds "
            "at concentrations that can exceed outdoor pollution levels. Switching to LPG, electric "
            "induction cooking, or other clean fuels significantly reduces indoor air pollution exposure. "
            "Adequate kitchen ventilation is critical when solid fuels must be used."
        ),
        "source_name": "WHO - Household Air Pollution",
        "source_url": "https://www.who.int/news-room/fact-sheets/detail/household-air-pollution-and-health",
        "document_type": "guideline",
        "published_date": "2022-11-28",
    },
    {
        "id": "children-air-quality",
        "text": (
            "Children are particularly vulnerable to air pollution because they breathe more air "
            "relative to their body weight than adults, their lungs and immune systems are still developing, "
            "and they spend more time outdoors. Exposure to air pollution in childhood is linked to "
            "reduced lung function development, increased risk of respiratory infections, and cognitive "
            "development impacts. Schools should monitor AQI and modify outdoor activities during "
            "high-pollution periods. WHO recommends keeping children's environments as clean as possible."
        ),
        "source_name": "WHO - Air Pollution and Child Health",
        "source_url": "https://www.who.int/publications/i/item/9789241514019",
        "document_type": "research",
        "published_date": "2018-10-29",
    },
    {
        "id": "trees-air-quality",
        "text": (
            "Trees and vegetation can reduce local air pollution by absorbing certain gaseous pollutants "
            "through stomata and by intercepting some airborne particulate matter on leaf surfaces. "
            "However, the pollution removal capacity of urban trees is limited and cannot substitute "
            "for emission reductions. Dense tree canopy can also reduce air mixing and trap pollutants "
            "in street canyons under certain conditions. Trees provide co-benefits including cooling, "
            "noise reduction, and mental health improvements."
        ),
        "source_name": "European Environment Agency - Urban Tree Planting",
        "source_url": "https://www.eea.europa.eu/publications/urban-adaptation-to-climate-change",
        "document_type": "research",
        "published_date": "2020-05-01",
    },
]


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline.
    - Maintains a ChromaDB vector store with knowledge chunks.
    - Retrieves relevant context for user queries.
    - Passes context to IBM Granite for grounded answers.
    """

    def __init__(self, granite_service=None):
        self.granite = granite_service
        self._client = None
        self._collection = None
        self._embedder = None
        self._init_chromadb()
        self._init_embedder()

    def _init_chromadb(self):
        try:
            import chromadb
            self._client = chromadb.Client()  # in-memory for local dev
            self._collection = self._client.get_or_create_collection(
                name=settings.chromadb_collection,
                metadata={"hnsw:space": "cosine"},
            )
            # Seed with built-in knowledge
            self._seed_knowledge()
            logger.info(f"[RAG] ChromaDB initialized with {self._collection.count()} chunks")
        except ImportError:
            logger.warning("[RAG] ChromaDB not installed. RAG will use static fallback.")
        except Exception as exc:
            logger.error(f"[RAG] ChromaDB init failed: {exc}")

    def _init_embedder(self):
        try:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("[RAG] Sentence transformer embedder loaded.")
        except ImportError:
            logger.warning("[RAG] sentence-transformers not installed. Using simple matching.")
        except Exception as exc:
            logger.error(f"[RAG] Embedder init failed: {exc}")

    def _seed_knowledge(self):
        if self._collection is None:
            return
        try:
            existing_ids = set(self._collection.get()["ids"])
            new_docs = [d for d in SEED_KNOWLEDGE if d["id"] not in existing_ids]
            if not new_docs:
                return
            self._collection.add(
                ids=[d["id"] for d in new_docs],
                documents=[d["text"] for d in new_docs],
                metadatas=[{
                    "source_name": d["source_name"],
                    "source_url": d.get("source_url", ""),
                    "document_type": d.get("document_type", ""),
                    "published_date": d.get("published_date", ""),
                } for d in new_docs],
            )
            logger.info(f"[RAG] Seeded {len(new_docs)} knowledge chunks.")
        except Exception as exc:
            logger.warning(f"[RAG] Seeding failed: {exc}")

    def add_document(self, doc_id: str, text: str, metadata: Dict[str, Any]):
        """Add a document chunk to the knowledge base."""
        if self._collection is None:
            return
        try:
            self._collection.add(ids=[doc_id], documents=[text], metadatas=[metadata])
        except Exception as exc:
            logger.error(f"[RAG] add_document failed: {exc}")

    def retrieve(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """
        Retrieve the most relevant knowledge chunks for a query.
        Returns a list of dicts with 'text' and 'metadata'.
        """
        if self._collection is None:
            return self._fallback_retrieve(query)
        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=min(n_results, self._collection.count()),
            )
            chunks = []
            for i, doc in enumerate(results.get("documents", [[]])[0]):
                meta = results.get("metadatas", [[]])[0][i] if results.get("metadatas") else {}
                dist = results.get("distances", [[]])[0][i] if results.get("distances") else 0
                chunks.append({
                    "text": doc,
                    "metadata": meta,
                    "relevance_score": round(1 - dist, 4),
                })
            return chunks
        except Exception as exc:
            logger.error(f"[RAG] retrieve() failed: {exc}")
            return self._fallback_retrieve(query)

    def _fallback_retrieve(self, query: str) -> List[Dict[str, Any]]:
        """Simple keyword-based fallback when ChromaDB is unavailable."""
        query_lower = query.lower()
        scored = []
        for doc in SEED_KNOWLEDGE:
            score = sum(1 for word in query_lower.split() if word in doc["text"].lower())
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "text": doc["text"],
                "metadata": {
                    "source_name": doc["source_name"],
                    "source_url": doc.get("source_url", ""),
                    "published_date": doc.get("published_date", ""),
                },
                "relevance_score": min(1.0, score / 5),
            }
            for score, doc in scored[:5]
        ]

    async def answer(
        self,
        question: str,
        aqi_context: Optional[Dict[str, Any]] = None,
        user_profile: Optional[Dict[str, Any]] = None,
        n_context_chunks: int = 4,
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Full RAG pipeline: retrieve → build prompt → generate with Granite.
        Returns (answer_text, list_of_sources).
        """
        # 1. Retrieve relevant chunks
        chunks = self.retrieve(question, n_results=n_context_chunks)
        context_texts = [c["text"] for c in chunks]
        sources = [c["metadata"] for c in chunks if c.get("metadata", {}).get("source_name")]

        # 2. Build prompt
        if self.granite is None:
            return self._fallback_answer(question, context_texts, aqi_context), sources

        prompt = self.granite.build_rag_prompt(
            question=question,
            context_chunks=context_texts,
            aqi_context=aqi_context,
            user_profile=user_profile,
        )

        # 3. Generate with Granite
        try:
            answer = await self.granite.generate(prompt, max_tokens=400)
            return answer.strip(), sources
        except Exception as exc:
            logger.warning(f"[RAG] Granite generation failed: {exc}")
            return self._fallback_answer(question, context_texts, aqi_context), sources

    def _fallback_answer(
        self, question: str, context_texts: List[str], aqi_context: Optional[Dict] = None
    ) -> str:
        """Generate a basic answer from context when Granite is unavailable."""
        q_lower = question.lower()

        if aqi_context:
            city = aqi_context.get("city", "your city")
            aqi = aqi_context.get("aqi_value", "unknown")
            category = aqi_context.get("aqi_category", "unknown")

            if any(w in q_lower for w in ["safe", "outside", "outdoor", "go out"]):
                safe_categories = {"Good", "Satisfactory"}
                if category in safe_categories:
                    return f"Based on current AQI data, air quality in {city} is {category} (AQI: {aqi}). Most people can safely go outdoors. Sensitive individuals should monitor for any discomfort."
                else:
                    return f"Current AQI in {city} is {aqi} ({category}). It is advisable to limit outdoor exposure. Sensitive groups including children, elderly, and those with respiratory conditions should especially avoid prolonged outdoor activity."

            if any(w in q_lower for w in ["aqi", "air quality", "pollution", "index"]):
                return f"The current AQI in {city} is {aqi}, which is classified as {category} on the Indian National Air Quality Index (NAQI). AQI is calculated from measurements of PM2.5, PM10, NO2, SO2, CO, and O3."

        # Return first relevant context chunk if available
        if context_texts:
            return f"Based on available information: {context_texts[0][:500]}... For complete guidance, please consult the official source linked in the references."

        return "I don't have enough information to answer this question accurately. Please consult official government air quality portals or healthcare professionals for guidance."
