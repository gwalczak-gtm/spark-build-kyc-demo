# 🛡️ XTB KYC Agent Showcase: Vibe Coding for Compliance & AML

> [!IMPORTANT]
> **Disclaimer & Notice:** This repository and application were created purely as a **showcase and proof-of-concept** to support discussion around adapting **Vibe Coding** methodologies to KYC/AML application development. All generated artifacts, search matches, entity scores, risk ratings, and outcomes produced by this demo are **not expected to be factually correct, verified, or legally binding**. It is strictly a technical demonstration environment.

---

## 📌 Project Context & Overview

This project demonstrates how **Vibe Coding** — an iterative, agentic, prompt-driven development workflow — can be applied to build sophisticated **KYC (Know Your Customer)** and **KYB (Know Your Business)** compliance applications. 

Developed using **Antigravity / Gemini Environment (GE)** in conjunction with specialized **SKILLS capabilities** (such as autonomous agent architecture, design orchestration, and modern web interfaces), the system illustrates an AI-driven multi-agent pipeline designed to automate Adverse Media, PEP (Politically Exposed Persons), and Sanctions screening for **XTB**.

---

## 🎯 Target Audience & Purpose

* **Created For:** **XTB** (Compliance, AML, Risk, and AI/Innovation Teams).
* **Objective:** To showcase how modern LLM-based multi-agent orchestration can reduce manual analyst workload, perform intelligent name disambiguation (eliminating False Positives), provide transparent audit trails, and keep the compliance analyst in control through a **Human-in-the-Loop** interface.

---

## 🏗️ Architecture & Multi-Agent Design

The application follows a 4-tier Multi-Agent Orchestrator pattern (aligned with Google FSI design principles):

```mermaid
graph TD
    A["👤 Analyst Input (Chat / Scenarios)"] --> B["1. Entity Profiler Agent"]
    B --> C["2. OSINT Search Agent (Google News & DDG)"]
    C --> D["3. Disambiguation Agent (False Positive Removal)"]
    D --> E["4. KYC Risk Scorer & Audit Trail Builder"]
    E --> F["📊 Interactive Analyst Dashboard & Pop-up Modal"]
    F --> G["👨‍⚖️ Human-in-the-Loop Decision (Approve/Reject/Escalate)"]
```

### Key Components:
1. **Entity Profiler Subagent (`kyc_profiler.py`):** Classifies the target entity (Individual vs. Corporate KYB) and generates multi-lingual, targeted OSINT search queries.
2. **OSINT Search Subagent (`kyc_search.py`):** Performs live internet queries (Google News RSS & DuckDuckGo) and extracts direct, real-world URLs.
3. **Disambiguation Subagent (`kyc_disambiguation.py`):** Compares context (dates, birthplaces, KRS numbers, former roles) to separate true matches from homonyms/namesakes (*False Positive Removal*).
4. **Risk Scorer Subagent (`kyc_scorer.py`):** Computes a weighted **KYC Risk Score (0–100)** across Sanctions (30%), Adverse Media (30%), PEP Status (25%), and Jurisdiction (15%), adjusted by Match Confidence.
5. **Conversational Analyst UI (`app.py`):** Built with Streamlit, featuring an interactive chat interface, an **Adverse Media Sources Pop-up Modal**, live risk gauges, and decision logging.

---

## 🚀 How to Run the Application

### Prerequisites
* Python 3.10 or higher
* [uv](https://github.com/astral-sh/uv) (recommended) or standard `pip` / `venv`
* Google Gemini API Key (optional for fallback demo mode)

### 1. Installation & Environment Setup

Clone or navigate to the repository directory:

```bash
cd /path/to/xtb-demo
```

Create a virtual environment and install dependencies:

```bash
# Using uv (fastest)
uv venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

*(Alternatively with standard python)*:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure API Keys (Optional)

Create a `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Add your Gemini API Key in `.env`:
```env
GEMINI_API_KEY="your-gemini-api-key-here"
```
*(Note: You can also enter or override the Gemini API Key directly in the application's sidebar UI).*

### 3. Launch the Web Interface

Run the Streamlit application on port 8080:

```bash
streamlit run app.py --server.port 8080 --server.address 0.0.0.0
```

Open your browser and navigate to:
* **Local:** [http://localhost:8080](http://localhost:8080)
* **Network:** `http://<your-ip>:8080`

---

## 🧪 Demo Scenarios to Try

Inside the web chat interface, you can test various scenarios using the input box or sidebar preset buttons:

1. **Individual Screening (PEP + Adverse Media):**
   > `Jan Kowalski, Polska, ur. 15.05.1982, były poseł, były dyrektor InvestX Sp. z o.o.`
2. **Corporate KYB Screening (Regulatory Notice / KNF):**
   > `InvestX Sp. z o.o., Polska, KRS 0000987654, usługi finansowe`
3. **Clean Profile Screening:**
   > `Anna Nowak, Polska, inżynier oprogramowania, Warszawa`

Each response includes a **`📰 Click to Open Adverse Media Sources`** pop-up button displaying extracted titles, sources, match confidence ratings, and direct clickable links.

---

## 📁 Repository Structure

```
xtb-demo/
├── app.py                      # Main Streamlit Chat Interface & Pop-up Modal
├── kyc_orchestrator.py         # Supervisor Orchestrator & Pipeline Logic
├── kyc_profiler.py             # Subagent 1: Entity Classification & Query Planning
├── kyc_search.py               # Subagent 2: OSINT Web & News Search Provider
├── kyc_disambiguation.py       # Subagent 3: Name Disambiguation & Match Confidence
├── kyc_scorer.py               # Subagent 4: Weighted KYC Risk Scoring Algorithm
├── kyc_models.py               # Pydantic Schemas & Audit Trail Models
├── kyc_agent_design_xtb.md     # Architectural Design Specification
├── requirements.txt            # Python Dependencies
├── .env.example                # Environment Variable Template
└── README.md                   # Project Documentation & Showcase Overview
```

---

## 📄 License & Usage

Created for demonstration and architectural discussion purposes for **XTB**. Not intended for production deployment without integration into authoritative AML/KYC commercial databases (e.g. Dow Jones, Refinitiv World-Check) and internal core banking systems.
