import os
from typing import Dict, Any, Callable, Optional
from google import genai
from kyc_models import AuditTrailReport, AnalystStatus
from kyc_profiler import KYCProfilerAgent
from kyc_search import KYCOSINTAgent
from kyc_disambiguation import KYCDisambiguationAgent
from kyc_scorer import KYCScorerAgent

class KYCOrchestrator:
    """Supervisor Agent / Flow Manager for XTB KYC Agent Pipeline.
    Orchestrates the sequence across Profiler, OSINT Search, Disambiguation, and Scorer.
    """

    def __init__(self, api_key: Optional[str] = None):
        key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=key) if key else None

        self.profiler = KYCProfilerAgent(client=self.client)
        self.searcher = KYCOSINTAgent()
        self.matcher = KYCDisambiguationAgent(client=self.client)
        self.scorer = KYCScorerAgent(client=self.client)

    def run_pipeline(
        self,
        raw_text_input: str,
        progress_callback: Optional[Callable[[str, int], None]] = None
    ) -> AuditTrailReport:
        """Executes the full 4-stage KYC Multi-Agent Pipeline."""

        # Stage 1: Profiling & Query Planning
        if progress_callback:
            progress_callback("Faza 1/4: Profilowanie podmiotu i generowanie zapytań OSINT...", 20)
        profile = self.profiler.profile_entity(raw_text_input)

        # Stage 2: OSINT Retrieval
        if progress_callback:
            progress_callback(f"Faza 2/4: Przeszukiwanie baz i otwartych mediów OSINT ({len(profile.search_queries)} zapytań)...", 45)
        raw_osint_items = self.searcher.execute_search(profile)

        # Stage 3: Disambiguation & Match Assessment
        if progress_callback:
            progress_callback(f"Faza 3/4: Odselekcjonowanie imienników i analiza False Positives ({len(raw_osint_items)} artykułów)...", 70)
        match_assessments = self.matcher.evaluate_matches(profile.input_data, raw_osint_items)

        # Stage 4: Risk Scoring & Dossier Generation
        if progress_callback:
            progress_callback("Faza 4/4: Kalkulacja KYC Risk Score i generowanie raportu audytowego...", 90)
        score_breakdown = self.scorer.calculate_score(profile.input_data, match_assessments)
        dossier = self.scorer.generate_dossier(profile.input_data, profile, match_assessments, score_breakdown)

        if progress_callback:
            progress_callback("Analiza zakończona sukcesem!", 100)

        return dossier

    def record_analyst_decision(self, dossier: AuditTrailReport, status: AnalystStatus, notes: str, reviewed_by: str = "Analyst") -> AuditTrailReport:
        """Updates the audit trail with the analyst's Human-in-the-Loop decision."""
        dossier.analyst_action = {
            "status": status.value,
            "notes": notes,
            "reviewed_by": reviewed_by,
            "decision_timestamp": dossier.timestamp
        }
        return dossier
