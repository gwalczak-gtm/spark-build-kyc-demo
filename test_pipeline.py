from kyc_orchestrator import KYCOrchestrator
from kyc_models import AnalystStatus

def test_kyc_agent_pipeline():
    print("=== Testing XTB KYC Agent Pipeline ===")
    orchestrator = KYCOrchestrator()

    # Scenario 1: PEP & Adverse Media Individual
    input_text = "Jan Kowalski, Polska, ur. 15.05.1982, był poseł na Sejm, były dyrektor InvestX"
    print(f"\n[Test 1] Processing: '{input_text}'")
    
    def progress_log(msg, pct):
        print(f"  [{pct}%] {msg}")

    dossier = orchestrator.run_pipeline(input_text, progress_callback=progress_log)

    print("\n--- TEST 1 RESULTS ---")
    print(f"Entity: {dossier.entity_input.name} ({dossier.entity_input.entity_type.value})")
    print(f"Risk Score: {dossier.score_breakdown.final_score}/100 ({dossier.score_breakdown.rating.value})")
    print(f"Match Confidence: {int(dossier.score_breakdown.match_confidence * 100)}%")
    print(f"Summary: {dossier.summary_executive}")
    print(f"Recommendation: {dossier.recommendation}")
    print(f"Red Flags: {dossier.key_red_flags}")
    print(f"Audit Trail Sources Count: {len(dossier.assessed_matches)}")

    # Human-in-the-Loop action
    dossier = orchestrator.record_analyst_decision(dossier, AnalystStatus.APPROVED, "Manual check passed after review.")
    print(f"Analyst Status: {dossier.analyst_action['status']}")
    assert dossier.score_breakdown.final_score > 0
    print("\n✅ Test 1 PASSED!")

    # Scenario 2: Corporate KYB Search
    corp_input = "InvestX Sp. z o.o., Polska, KRS 0000987654"
    print(f"\n[Test 2] Processing Corporate KYB: '{corp_input}'")
    dossier_corp = orchestrator.run_pipeline(corp_input, progress_callback=progress_log)
    print(f"Corporate Risk Score: {dossier_corp.score_breakdown.final_score}/100 ({dossier_corp.score_breakdown.rating.value})")
    print("✅ Test 2 PASSED!")

if __name__ == "__main__":
    test_kyc_agent_pipeline()
