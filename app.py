import streamlit as st
import json
import os
import urllib.parse
from dotenv import load_dotenv
from kyc_orchestrator import KYCOrchestrator
from kyc_models import RiskRating, AnalystStatus, AuditTrailReport

# Load environment variables
load_dotenv()

st.set_page_config(
    page_title="XTB KYC Agent - Adverse Media & PEP/Sanctions",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stApp { max-width: 1280px; margin: 0 auto; }
    .badge-critical { background-color: #ff4b4b; color: white; padding: 4px 12px; border-radius: 6px; font-weight: bold; }
    .badge-high { background-color: #ff8c00; color: white; padding: 4px 12px; border-radius: 6px; font-weight: bold; }
    .badge-medium { background-color: #f1c40f; color: black; padding: 4px 12px; border-radius: 6px; font-weight: bold; }
    .badge-low { background-color: #2ecc71; color: white; padding: 4px 12px; border-radius: 6px; font-weight: bold; }
    .source-box {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 12px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.title("🛡️ XTB KYC Agent")
st.sidebar.markdown("**Asystent Compliance & AML**")
st.sidebar.markdown("---")

api_key = st.sidebar.text_input("Gemini API Key", value=os.getenv("GEMINI_API_KEY", ""), type="password")
if api_key:
    os.environ["GEMINI_API_KEY"] = api_key

st.sidebar.markdown("### 📋 Przykładowe Scenariusze")
preset_triggered = None
if st.sidebar.button("👤 Scenariusz 1: Jan Kowalski (PEP + Adverse Media)"):
    preset_triggered = "Jan Kowalski, Polska, ur. 15.05.1982, były poseł, były dyrektor InvestX Sp. z o.o."

if st.sidebar.button("🏢 Scenariusz 2: InvestX Sp. z o.o. (Ostrzeżenie KNF)"):
    preset_triggered = "InvestX Sp. z o.o., Polska, KRS 0000987654, usługi finansowe"

if st.sidebar.button("👤 Scenariusz 3: Anna Nowak (Czysty Profil)"):
    preset_triggered = "Anna Nowak, Polska, inżynier oprogramowania, Warszawa"

if st.sidebar.button("🗑️ Wyszczyść Historię Czatu"):
    st.session_state["messages"] = []
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.info("Model: Multi-Agent Orchestrator (Profiler ➔ OSINT Search ➔ Disambiguation ➔ Scorer).")

# Title Header
st.title("🛡️ XTB Agent Screeningowy KYC / AML")
st.caption("Konwersacyjny asystent do automatycznego przeszukiwania Adverse Media, PEP i Sankcji")

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {
            "role": "assistant",
            "content": "Witaj w panelu XTB KYC Agent! Wpisz dane klienta (osoby fizycznej lub firmy), aby rozpocząć automatyczny screening OSINT, Adverse Media, PEP i Sankcji z bezpośrednimi odnośnikami do źródeł.",
            "dossier": None
        }
    ]

# Render Pop-up / Modal Contents for Adverse Media Sources
def render_adverse_media_popup_contents(dossier: AuditTrailReport, msg_index: int):
    st.markdown("### 📰 Lista Przeanalizowanych Źródeł Internetowych (OSINT)")
    st.caption("Wszystkie zidentyfikowane artykuły, wiadomości i rejestry publiczne dla analizowanego podmiotu:")
    
    all_sources = dossier.assessed_matches
    if not all_sources:
        st.info("Brak zidentyfikowanych źródeł internetowych.")
        return

    # Filter selector with unique key
    filter_option = st.radio("Filtruj źródła:", ["Wszystkie Źródła OSINT", "Tylko Potwierdzone Dopasowania (Matches)", "Tylko Adverse Media / Sankcje"], horizontal=True, key=f"radio_filter_{msg_index}")
    
    filtered = all_sources
    if filter_option == "Tylko Potwierdzone Dopasowania (Matches)":
        filtered = [s for s in all_sources if s.is_match]
    elif filter_option == "Tylko Adverse Media / Sankcje":
        filtered = [s for s in all_sources if s.adverse_media_severity > 0 or s.sanction_flag or s.pep_flag]

    st.markdown(f"**Wyświetlono {len(filtered)} z {len(all_sources)} dostępnych linków:**")
    st.markdown("---")

    for idx, m in enumerate(filtered, 1):
        status_tag = "🔴 ADVERSE MEDIA" if m.adverse_media_severity >= 70 else ("🟡 PEP / NOTICE" if m.pep_flag or m.sanction_flag else "🟢 PUBLIC RECORD")
        match_tag = "✅ Match" if m.is_match else "⚠️ False Positive"
        
        with st.container():
            st.markdown(f"#### {idx}. {m.item.title}")
            st.markdown(f"**Wydawca/Źródło:** `{m.item.publisher}` | **Kategoria:** `{m.item.category}` | **Status:** `{status_tag}` | `{match_tag}`")
            st.markdown(f"**Pewność dopasowania:** `{int(m.match_confidence * 100)}%` | **Severity:** `{m.adverse_media_severity}/100`")
            st.text(m.item.snippet)
            
            # Direct clickable URL link button
            st.markdown(f"🔗 **Direct URL Link:** [{m.item.url}]({m.item.url})")
            st.markdown("---")

# Render Helper for Dossier UI
def render_dossier_ui(dossier: AuditTrailReport, msg_index: int):
    sb = dossier.score_breakdown
    
    rating_class = "badge-low"
    if sb.rating == RiskRating.CRITICAL_RISK:
        rating_class = "badge-critical"
    elif sb.rating == RiskRating.HIGH_RISK:
        rating_class = "badge-high"
    elif sb.rating == RiskRating.MEDIUM_RISK:
        rating_class = "badge-medium"

    st.markdown(f"""
    <div style="padding:15px; border-radius:10px; background:rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.1); margin-bottom:15px;">
        <h3 style="margin:0;">Podmiot: <b>{dossier.entity_input.name}</b> ({dossier.entity_input.entity_type.value}) 
        <span class="{rating_class}" style="float:right;">{sb.rating.value} (Score: {sb.final_score}/100)</span>
        </h3>
        <p style="margin-top:10px; color:#ddd;"><b>Rekomendacja Agenta:</b> {dossier.recommendation}</p>
    </div>
    """, unsafe_allow_html=True)

    # POP-UP BUTTON FOR ADVERSE MEDIA SOURCES
    c_popup, c_dummy = st.columns([1, 2])
    with c_popup:
        with st.popover("📰 Click to Open Adverse Media Sources (Pop-up)", use_container_width=True, key=f"popover_{msg_index}"):
            render_adverse_media_popup_contents(dossier, msg_index)

    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric("KYC Risk Score", f"{sb.final_score} / 100")
    with m2:
        st.metric("Sanctions Score", f"{sb.sanctions_score}")
    with m3:
        st.metric("Adverse Media", f"{sb.adverse_media_score}")
    with m4:
        st.metric("PEP Score", f"{sb.pep_score}")
    with m5:
        st.metric("Match Confidence", f"{int(sb.match_confidence * 100)}%")

    t1, t2, t3, t4 = st.tabs(["📝 Podsumowanie", "🔗 Wszystkie Linki i Źródła OSINT", "🔍 Disambiguation (False Positives)", "📄 JSON Audit Trail Schema"])

    with t1:
        st.write(dossier.summary_executive)
        if dossier.key_red_flags:
            st.markdown("**🚨 Wykryte Czynniki Ryzyka (Red Flags):**")
            for rf in dossier.key_red_flags:
                st.warning(f"• {rf}")
        else:
            st.success("Brak krytycznych czynników ryzyka (Clean Profile).")

    with t2:
        st.markdown("#### Lista Wszystkich Dostępnych Linków i Źródeł Internetowych:")
        for idx, m in enumerate(dossier.assessed_matches, 1):
            st.markdown(f"**{idx}. [{m.item.publisher}] [{m.item.title}]({m.item.url})**")
            st.caption(f"URL: `{m.item.url}` | Confidence: `{int(m.match_confidence * 100)}%` | Severity: `{m.adverse_media_severity}/100`")
            st.text(m.item.snippet)
            st.markdown("---")

    with t3:
        for a in dossier.assessed_matches:
            status_icon = "✅ Match" if a.is_match else "❌ False Positive"
            with st.expander(f"{status_icon}: {a.item.title} (Confidence: {int(a.match_confidence * 100)}%)"):
                st.write(f"**Uzasadnienie Agenta:** {a.match_reasoning}")
                st.write(f"**Link:** [{a.item.url}]({a.item.url})")
                st.write(f"**Snippet:** {a.item.snippet}")

    with t4:
        st.json(dossier.model_dump())

    # Human-in-the-Loop Decision
    st.markdown("**👨‍⚖️ Decyzja Analityka Compliance:**")
    action_status = dossier.analyst_action.get("status", "PENDING")
    
    if action_status != "PENDING":
        st.info(f"Status Decyzji: **{action_status}** | Uwagi: {dossier.analyst_action.get('notes', 'Brak')}")
    else:
        notes_key = f"notes_{msg_index}"
        notes = st.text_input("Uwagi / Komentarz audytowy:", key=notes_key)
        
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("✅ Zatwierdź Klienta", key=f"app_{msg_index}", use_container_width=True):
                dossier.analyst_action = {"status": AnalystStatus.APPROVED.value, "notes": notes, "reviewed_by": "Analyst_01"}
                st.success("Zatwierdzono klienta w systemie.")
                st.rerun()
        with c2:
            if st.button("⛔ Odrzuć Klienta", key=f"rej_{msg_index}", use_container_width=True):
                dossier.analyst_action = {"status": AnalystStatus.REJECTED.value, "notes": notes, "reviewed_by": "Analyst_01"}
                st.error("Odrzucono klienta.")
                st.rerun()
        with c3:
            if st.button("⚠️ Eskaluj do MLRO", key=f"esc_{msg_index}", use_container_width=True):
                dossier.analyst_action = {"status": AnalystStatus.ESCALATED.value, "notes": notes, "reviewed_by": "Analyst_01"}
                st.warning("Eskalowano do MLRO.")
                st.rerun()

# Display Chat History
for idx, msg in enumerate(st.session_state["messages"]):
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        if msg.get("dossier"):
            render_dossier_ui(msg["dossier"], idx)

# Process New Prompt
user_prompt = preset_triggered or st.chat_input("Wpisz dane klienta (np. Jan Kowalski, ur. 15.05.1982, były poseł)...")

if user_prompt:
    st.session_state["messages"].append({"role": "user", "content": user_prompt, "dossier": None})
    with st.chat_message("user"):
        st.write(user_prompt)

    with st.chat_message("assistant"):
        status_container = st.status("🚀 Uruchamiam Multi-Agent OSINT Search...", expanded=True)
        
        def update_status(msg: str, pct: int):
            status_container.write(f"[{pct}%] {msg}")

        try:
            orchestrator = KYCOrchestrator(api_key=api_key)
            dossier = orchestrator.run_pipeline(user_prompt, progress_callback=update_status)
            status_container.update(label="✅ Analiza KYC zakończona pomyślnie!", state="complete", expanded=False)

            assistant_msg = f"Przeprowadziłem analizę OSINT & Adverse Media dla podmiotu **{dossier.entity_input.name}**. Wynik ryzyka: **{dossier.score_breakdown.final_score}/100** ({dossier.score_breakdown.rating.value}). Kliknij przycisk **Adverse Media Sources**, aby wyświetlić pop-up ze wszystkimi linkami."
            
            st.session_state["messages"].append({
                "role": "assistant",
                "content": assistant_msg,
                "dossier": dossier
            })
            
            st.rerun()

        except Exception as e:
            status_container.update(label="❌ Błąd podczas analizy KYC", state="error", expanded=True)
            st.error(f"Szczegóły błędu: {e}")
