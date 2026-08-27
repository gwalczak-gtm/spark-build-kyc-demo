import json
import os
from typing import List, Tuple
from google import genai
from google.genai import types
from kyc_models import EntityInput, MatchAssessment, RiskScoreBreakdown, RiskRating, AuditTrailReport, EntityProfile

class KYCScorerAgent:
    """Subagent 4: KYC Risk Scoring & Dossier Agent
    Calculates weighted KYC Risk Score and generates executive summary,
    red flags list, and actionable recommendations.
    """

    HIGH_RISK_JURISDICTIONS = ["IR", "KP", "RU", "BY", "SY", "MM"]
    MEDIUM_RISK_JURISDICTIONS = ["KY", "PA", "TR", "AE"]

    def __init__(self, client: genai.Client = None):
        api_key = os.getenv("GEMINI_API_KEY")
        if client:
            self.client = client
        elif api_key:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None

    def calculate_score(self, entity_input: EntityInput, assessments: List[MatchAssessment]) -> RiskScoreBreakdown:
        # Filter matches with confidence >= 0.4
        matched = [a for a in assessments if a.is_match and a.match_confidence >= 0.4]

        # 1. Sanctions Score (0-100)
        sanctions_score = 100 if any(a.sanction_flag for a in matched) else 0

        # 2. PEP Score (0-100)
        pep_score = 0
        if any(a.pep_flag for a in matched):
            pep_score = 100 if "minister" in str(entity_input.role_or_industry).lower() or "poseł" in str(entity_input.role_or_industry).lower() else 75

        # 3. Adverse Media Severity (0-100)
        adverse_media_score = max([a.adverse_media_severity for a in matched], default=0)

        # 4. Jurisdiction Score (0-100)
        country = (entity_input.country or "PL").upper()
        if country in self.HIGH_RISK_JURISDICTIONS:
            jurisdiction_score = 100
        elif country in self.MEDIUM_RISK_JURISDICTIONS:
            jurisdiction_score = 50
        else:
            jurisdiction_score = 10

        # Calculate max match confidence among valid matches
        avg_confidence = max([a.match_confidence for a in matched], default=1.0 if not matched else 0.5)

        # Weighted Raw Score
        raw_score = (0.30 * sanctions_score) + (0.25 * pep_score) + (0.30 * adverse_media_score) + (0.15 * jurisdiction_score)
        
        # Apply Match Confidence multiplier if findings exist
        if matched:
            final_score = int(round(raw_score * avg_confidence))
        else:
            # Clean profile: base risk is jurisdiction risk
            final_score = int(round(jurisdiction_score * 0.5))

        # Rating categorization
        if final_score >= 80:
            rating = RiskRating.CRITICAL_RISK
        elif final_score >= 55:
            rating = RiskRating.HIGH_RISK
        elif final_score >= 25:
            rating = RiskRating.MEDIUM_RISK
        else:
            rating = RiskRating.LOW_RISK

        return RiskScoreBreakdown(
            pep_score=pep_score,
            sanctions_score=sanctions_score,
            adverse_media_score=adverse_media_score,
            jurisdiction_score=jurisdiction_score,
            raw_score=round(raw_score, 2),
            match_confidence=round(avg_confidence, 2),
            final_score=final_score,
            rating=rating
        )

    def generate_dossier(
        self,
        entity_input: EntityInput,
        profile: EntityProfile,
        assessments: List[MatchAssessment],
        score_breakdown: RiskScoreBreakdown
    ) -> AuditTrailReport:
        
        red_flags = []
        for a in assessments:
            if a.is_match and a.match_confidence >= 0.4:
                red_flags.extend(a.key_findings)
                if a.adverse_media_severity >= 70:
                    red_flags.append(f"High Adverse Media ({a.item.publisher}): {a.item.title}")

        red_flags = list(dict.fromkeys(red_flags))  # Deduplicate

        summary_exec = ""
        recommendation = ""

        if self.client:
            try:
                summary_exec, recommendation = self._generate_llm_summary(entity_input, score_breakdown, assessments, red_flags)
            except Exception as e:
                print(f"[ScorerAgent] Gemini summary generation warning: {e}")

        if not summary_exec:
            summary_exec = f"Analiza KYC dla podmiotu '{entity_input.name}' ({entity_input.entity_type.value}) z jurysdykcji {entity_input.country}. Wskaźnik ryzyka wyliczony na {score_breakdown.final_score}/100 ({score_breakdown.rating.value}). Przeanalizowano {len(assessments)} potencjalnych wpisów OSINT."
            
            if score_breakdown.rating == RiskRating.CRITICAL_RISK:
                recommendation = "ODMOWA / ESKALACJA: Podmiot figuruje na listach sankcyjnych lub ma krytyczne wpisy ws. przestępstw finansowych. Wymagana natychmiastowa eskalacja do MLRO."
            elif score_breakdown.rating == RiskRating.HIGH_RISK:
                recommendation = "EDD (Enhanced Due Diligence): Wymagane dodatkowe dokumenty dotyczące źródła pochodzenia majątku (SoW/SoF) oraz weryfikacji tożsamości."
            elif score_breakdown.rating == RiskRating.MEDIUM_RISK:
                recommendation = "STANDARD REVIEW: Analityk powinien przejrzeć podlinkowane źródła OSINT i zatwierdzić wpis z ewentualnymi uwagami."
            else:
                recommendation = "APPROVE: Brak istotnych czynników ryzyka. Profil czysty, rekomendowane szybkie zatwierdzenie."

        return AuditTrailReport(
            entity_input=entity_input,
            profile=profile,
            assessed_matches=assessments,
            score_breakdown=score_breakdown,
            summary_executive=summary_exec,
            key_red_flags=red_flags,
            recommendation=recommendation
        )

    def _generate_llm_summary(
        self,
        entity: EntityInput,
        score: RiskScoreBreakdown,
        assessments: List[MatchAssessment],
        red_flags: List[str]
    ) -> Tuple[str, str]:
        
        matches_text = "\n".join([f"- [{a.item.publisher}] {a.item.title} (Confidence: {a.match_confidence}, Severity: {a.adverse_media_severity})" for a in assessments if a.is_match])

        prompt = f"""
        Jesteś Głównym Analitykiem Compliance w XTB.
        Przygotuj zwięzłe podsumowanie egzekucyjne oraz rekomendację biznesową dla analityka AML na podstawie wyników analizy KYC.

        Dane podmiotu: {entity.name} ({entity.entity_type.value}), Kraj: {entity.country}
        Wyliczony Risk Score: {score.final_score}/100 (Kategoria: {score.rating.value})
        Wygenerowane Cząstkowe Wyniki:
        - PEP Score: {score.pep_score}
        - Sanctions Score: {score.sanctions_score}
        - Adverse Media Score: {score.adverse_media_score}
        - Match Confidence: {score.match_confidence}

        Wykryte pasujące nagłówki OSINT:
        {matches_text if matches_text else "Brak pasujących negatywnych wpisów OSINT."}

        Napisz krótkie podsumowanie w języku polskim w formacie JSON:
        {{
            "summary_executive": "Zwięzłe (2-3 zdania) podsumowanie ustaleń...",
            "recommendation": "Konkretna rekomendowana decyzja dla analityka Compliance XTB..."
        }}
        """

        response = self.client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2
            )
        )

        data = json.loads(response.text)
        return data.get("summary_executive", ""), data.get("recommendation", "")
