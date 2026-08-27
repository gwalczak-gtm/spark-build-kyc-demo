import json
import os
from typing import Dict, Any
from google import genai
from google.genai import types
from kyc_models import EntityInput, EntityProfile, EntityType, SearchQuery

class KYCProfilerAgent:
    """Subagent 1: Profiler & Query Planner
    Parses analyst input text, determines EntityType (Individual vs. Corporate),
    and generates targeted multi-lingual OSINT search queries with AML risk keywords.
    """

    def __init__(self, client: genai.Client = None):
        api_key = os.getenv("GEMINI_API_KEY")
        if client:
            self.client = client
        elif api_key:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None

    def profile_entity(self, raw_text_or_input: str) -> EntityProfile:
        """Parses input and builds EntityProfile with multi-lingual OSINT search queries."""
        if self.client:
            try:
                return self._profile_with_gemini(raw_text_or_input)
            except Exception as e:
                print(f"[ProfilerAgent] Gemini API warning: {e}. Falling back to heuristic profiler.")
        
        return self._profile_heuristic(raw_text_or_input)

    def _profile_with_gemini(self, text: str) -> EntityProfile:
        prompt = f"""
        You are an expert Compliance AML Analyst for XTB brokerage.
        Analyze the following text describing a customer or entity:
        "{text}"

        Extract structured entity details and generate targeted OSINT search queries in Polish, English, Spanish, and German.
        Categories for queries: PEP, SANCTIONS, ADVERSE_MEDIA, GENERAL.

        Return ONLY a JSON object with this structure:
        {{
            "entity_type": "INDIVIDUAL" or "CORPORATE",
            "name": "Full Name or Legal Company Name",
            "country": "PL" (or two-letter country code),
            "registration_id_or_pesel": "PESEL/KRS/NIP/LEI if present, else null",
            "dob_or_founding_date": "Date of birth or incorporation date if present, else null",
            "role_or_industry": "Occupation, PEP role, or industry if present, else null",
            "key_attributes": ["attribute 1", "attribute 2"],
            "search_queries": [
                {{"query_text": "\"Jan Kowalski\" AND (aresztowanie OR zarzuty OR oszustwo)", "language": "PL", "category": "ADVERSE_MEDIA"}},
                {{"query_text": "\"Jan Kowalski\" AND (politician OR MP OR minister)", "language": "EN", "category": "PEP"}},
                {{"query_text": "\"Jan Kowalski\" AND (sanctions OR OFAC OR KAS)", "language": "EN", "category": "SANCTIONS"}}
            ]
        }}
        """

        response = self.client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1
            )
        )

        data = json.loads(response.text)
        
        entity_input = EntityInput(
            entity_type=EntityType(data.get("entity_type", "INDIVIDUAL")),
            name=data.get("name", text),
            country=data.get("country", "PL"),
            registration_id_or_pesel=data.get("registration_id_or_pesel"),
            dob_or_founding_date=data.get("dob_or_founding_date"),
            role_or_industry=data.get("role_or_industry"),
            raw_input=text
        )

        queries = [
            SearchQuery(
                query_text=q["query_text"],
                language=q.get("language", "PL"),
                category=q.get("category", "GENERAL")
            )
            for q in data.get("search_queries", [])
        ]

        return EntityProfile(
            input_data=entity_input,
            search_queries=queries,
            key_attributes=data.get("key_attributes", [])
        )

    def _profile_heuristic(self, text: str) -> EntityProfile:
        """Fallback heuristic profiler when API is offline or unavailable."""
        is_corp = any(kw in text.upper() for kw in ["SP. Z O.O.", "SPÓŁKA", "S.A.", "INC", "LTD", "CORP", "GMBH", "KRS", "NIP"])
        entity_type = EntityType.CORPORATE if is_corp else EntityType.INDIVIDUAL
        
        name = text.split(",")[0].strip()
        
        queries = []
        if entity_type == EntityType.INDIVIDUAL:
            queries.extend([
                SearchQuery(query_text=f'"{name}" AND (aresztowanie OR zarzuty OR oszustwo OR pranie pieniędzy)', language="PL", category="ADVERSE_MEDIA"),
                SearchQuery(query_text=f'"{name}" AND (poseł OR minister OR polityk OR PEP)', language="PL", category="PEP"),
                SearchQuery(query_text=f'"{name}" AND (sanctions OR OFAC OR KAS OR lista sankcyjna)', language="EN", category="SANCTIONS"),
                SearchQuery(query_text=f'"{name}" AND (fraud OR arrest OR investigation OR court)', language="EN", category="ADVERSE_MEDIA")
            ])
        else:
            queries.extend([
                SearchQuery(query_text=f'"{name}" AND (sankcje OR KAS OR UOKiK OR KNF)', language="PL", category="SANCTIONS"),
                SearchQuery(query_text=f'"{name}" AND (oszustwo OR wyłudzenie OR upadłość OR śledztwo)', language="PL", category="ADVERSE_MEDIA"),
                SearchQuery(query_text=f'"{name}" AND (fraud OR sanctions OR money laundering)', language="EN", category="ADVERSE_MEDIA")
            ])

        entity_input = EntityInput(
            entity_type=entity_type,
            name=name,
            country="PL",
            raw_input=text
        )

        return EntityProfile(
            input_data=entity_input,
            search_queries=queries,
            key_attributes=["Automated heuristic profiling"]
        )
