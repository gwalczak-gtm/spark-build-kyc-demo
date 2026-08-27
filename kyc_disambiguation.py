import json
import os
from typing import List
from google import genai
from google.genai import types
from kyc_models import EntityInput, OSINTItem, MatchAssessment

class KYCDisambiguationAgent:
    """Subagent 3: Name Disambiguation & Entity Matcher
    Filters out False Positives by analyzing whether retrieved OSINT items
    match the exact subject (considering age/DOB, country, KRS/NIP, role, context).
    """

    def __init__(self, client: genai.Client = None):
        api_key = os.getenv("GEMINI_API_KEY")
        if client:
            self.client = client
        elif api_key:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None

    def evaluate_matches(self, entity_input: EntityInput, items: List[OSINTItem]) -> List[MatchAssessment]:
        assessments: List[MatchAssessment] = []
        
        for item in items:
            if self.client:
                try:
                    assessment = self._assess_with_gemini(entity_input, item)
                    assessments.append(assessment)
                    continue
                except Exception as e:
                    print(f"[DisambiguationAgent] Gemini warning: {e}. Using heuristic assessment.")
            
            assessment = self._assess_heuristic(entity_input, item)
            assessments.append(assessment)

        return assessments

    def _assess_with_gemini(self, entity: EntityInput, item: OSINTItem) -> MatchAssessment:
        prompt = f"""
        You are an expert AML Entity Matching Disambiguation Agent.
        
        Subject to check:
        - Name / Entity: {entity.name}
        - Entity Type: {entity.entity_type.value}
        - Country: {entity.country}
        - Reg ID / PESEL / KRS: {entity.registration_id_or_pesel or "Not provided"}
        - DOB / Founding Date: {entity.dob_or_founding_date or "Not provided"}
        - Role / Industry: {entity.role_or_industry or "Not provided"}

        OSINT News/Record Item:
        - Title: {item.title}
        - Publisher: {item.publisher}
        - Snippet: {item.snippet}

        Determine:
        1. Does this news item refer to the EXACT subject described above, or is it a different person/company with a similar name (False Positive)?
        2. Calculate `match_confidence` (0.0 = completely different person/company, 1.0 = exact match).
        3. Rate `adverse_media_severity` (0 = no negative news, 30 = civil dispute, 70 = fraud/investigation/regulatory warning, 100 = money laundering/organized crime/sanctions).
        4. Is there a PEP flag (`pep_flag`) or Sanction flag (`sanction_flag`)?

        Return ONLY a JSON object with this format:
        {{
            "is_match": true or false,
            "match_confidence": 0.85,
            "match_reasoning": "Explanation why this is or isn't a match...",
            "adverse_media_severity": 75,
            "pep_flag": false,
            "sanction_flag": false,
            "key_findings": ["Finding 1", "Finding 2"]
        }}
        """

        response = self.client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0
            )
        )

        data = json.loads(response.text)

        return MatchAssessment(
            item=item,
            is_match=data.get("is_match", False),
            match_confidence=float(data.get("match_confidence", 0.0)),
            match_reasoning=data.get("match_reasoning", ""),
            adverse_media_severity=int(data.get("adverse_media_severity", 0)),
            pep_flag=data.get("pep_flag", False),
            sanction_flag=data.get("sanction_flag", False),
            key_findings=data.get("key_findings", [])
        )

    def _assess_heuristic(self, entity: EntityInput, item: OSINTItem) -> MatchAssessment:
        """Heuristic rule-based matching fallback."""
        text = (item.title + " " + item.snippet).lower()
        name_tokens = [t.lower() for t in entity.name.split() if len(t) > 2]
        
        token_matches = sum(1 for t in name_tokens if t in text)
        is_name_match = token_matches == len(name_tokens) if name_tokens else False

        match_confidence = 0.0
        if is_name_match:
            match_confidence = 0.6
            if entity.role_or_industry and entity.role_or_industry.lower() in text:
                match_confidence += 0.25
            if entity.registration_id_or_pesel and entity.registration_id_or_pesel.lower() in text:
                match_confidence = 0.95

        pep = any(kw in text for kw in ["poseł", "minister", "senator", "pep", "politician", "oświadczenie majątkowe"])
        sanction = any(kw in text for kw in ["sankcj", "sanctions", "ofac", "lista ostrzeżeń", "knf", "fca"])
        
        severity = 0
        if any(kw in text for kw in ["pranie pieniędzy", "money laundering", "przestępczość zorganizowana"]):
            severity = 100
        elif any(kw in text for kw in ["aresztowani", "oszustw", "zarzuty", "śledztwo", "fraud", "arrest"]):
            severity = 75
        elif any(kw in text for kw in ["spór", "pozew", "uokik"]):
            severity = 35

        return MatchAssessment(
            item=item,
            is_match=match_confidence >= 0.5,
            match_confidence=round(match_confidence, 2),
            match_reasoning=f"Heuristic text analysis found {token_matches}/{len(name_tokens)} name tokens.",
            adverse_media_severity=severity,
            pep_flag=pep,
            sanction_flag=sanction,
            key_findings=[f"Identified {item.category} mention."] if severity > 0 or pep or sanction else []
        )
