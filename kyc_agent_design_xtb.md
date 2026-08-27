# Specyfikacja Architektoniczna i Plan Agentów KYC dla XTB

## 1. Podsumowanie Wymagań (Understanding Summary)

* **Główny cel:** Stworzenie autonomicznego agenta AI (Asystenta Compliance/AML) dla XTB automatyzującego procesy **Adverse Media & PEP/Sankcje Screening**, czerpiącego ze wzorców Google FSI (*PropertyIntel / CommSurveillance / CDDKYC Risk*).
* **Obsługiwane podmioty:** 
  * Osoby Fizyczne (Individuals)
  * Osoby Prawne (Corporate / KYB – firmy i organizacje)
* **Tryb operacyjny:** **Human-in-the-Loop** – Agent wykonuje pogłębiony OSINT, ocenia dopasowanie tożsamości, kalkuluje punktację ryzyka (KYC Risk Score) i przedstawia ustrukturyzowany raport analitykowi AML do zatwierdzenia.
* **Interfejs demonstracyjny (Demo POC):** Analityk wprowadza dane klienta (Imię, Nazwisko/Nazwa firmy, Kraj, ID/PESEL/KRS) bezpośrednio w oknie czatu agenta.
* **Źródła danych:**
  * **Etap I (POC):** Otwarte źródła OSINT oraz domeny publiczne (Web & News Search).
  * **Etap II (Produkcja):** Modułowa architektura umożliwiająca wpięcie komercyjnych baz AML (Refinitiv World-Check, Dow Jones) oraz wewnętrznych systemów danych XTB za pomocą abstrakcyjnego interfejsu dostawców.
* **Kluczowe wskaźniki KPI:**
  * Redukcja fałszywych alarmów (False Positives) o 60–70%.
  * Czas weryfikacji skrócony z kilkunastu minut do kilkudziesięciu sekund.
  * Wielojęzyczność (PL, EN, ES, DE) i inteligentne rozróżnianie imienników (*Name Disambiguation*).
  * Pełny ślad audytowy (**Audit Trail**) z aktywnymi linkami źródłowymi.

---

## 2. Założenia Projektowe i Ograniczenia (Assumptions & Constraints)

1. **Stos technologiczny:** Rozwiązanie oparte na ekosystemie Google Cloud / Vertex AI (Gemini 2.5/3.6, Agent Development Kit - ADK, Vertex AI Search/Agent Engine).
2. **Bezpieczeństwo i PII:** Zapytania kierowane do publicznych wyszukiwarek są anonimizowane; dane osobowe są przetwarzane zgodnie z normami RODO/GDPR.
3. **Modułowość dostawców:** Komercyjne API AML traktowane są jako wymienne wtyczki (Plugins/Tools) podłączane pod wspólną warstwę ujednoliconych danych.

---

## 3. Rejestr Decyzji (Decision Log)

| ID | Decyzja | Rozważane Alternatywy | Uzasadnienie Wyboru |
| :--- | :--- | :--- | :--- |
| **DEC-01** | Zakres: Screening Adverse Media & PEP/Sankcje dla Osób Fizycznych i Firm | Pełny Onboarding (z OCR dowodów) vs. Tylko Adverse Media | Screening PEP/Sankcji i Adverse Media to obszar o najwyższym stopniu ręcznej pracy analityków AML w XTB. |
| **DEC-02** | Architektura Multi-Agent Orchestrator (ADK) | Monolityczny Single-Agent vs. RAG Pipeline | Rozdzielenie odpowiedzialności (Profiler, Searcher, Matcher, Scorer) drastycznie obniża fałszywe alarmy i ułatwia rozwój. |
| **DEC-03** | Human-in-the-Loop z wprowadzaniem danych w czacie | Pełna automatyzacja (Straight-Through) | Wymóg regulacyjny FSI – ostateczna decyzja musi należeć do analityka Compliance; wprowadzanie w czacie idealnie pasuje pod interaktywne demo. |
| **DEC-04** | Dwuetapowa strategia źródeł (OSINT najpierw, komercyjne API jako moduł) | Wymóg komercyjnego API od I dnia | Pozwala na błyskawiczne zbudowanie działającego POC bez blokad licencyjnych, zachowując gotowość na produkcję. |

---

## 4. Architektura Systemu i Komponenty

```
                  [ Analityk w Czacie XTB ]
                              │
                              ▼
                ┌───────────────────────────┐
                │   KYC Supervisor Agent    │
                │  (Orchestrator & Flow)    │
                └─────────────┬─────────────┘
                              │
  ┌───────────────────┬───────┴───────────┬───────────────────┐
  ▼                   ▼                   ▼                   ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌───────────────────┐
│  Subagent 1  │ │  Subagent 2  │ │  Subagent 3  │ │    Subagent 4     │
│Profiler & Query│ OSINT Search │ │Disambiguation│ │Scoring & Dossier  │
└──────────────┘ └──────────────┘ └──────────────┘ └───────────────────┘
```

### Opis Komponentów:

1. **KYC Supervisor Agent (Orchestrator):**
   * Zarządza stanem konwersacji w czacie.
   * Koordynuje wykonanie zadań przez subagenty.
   * Odbiera i zapisuje końcową decyzję analityka (`Approve` / `Reject` / `Escalate`).

2. **Subagent 1: Profiler & Query Planner:**
   * Wykrywa typ podmiotu (`INDIVIDUAL` vs. `CORPORATE`).
   * Generuje wielojęzyczne słowa kluczowe OSINT, synonimy, warianty nazw i numerów rejestrowych (KRS, NIP, LEI) oraz słowa ryzyka AML w językach PL, EN, ES, DE.

3. **Subagent 2: OSINT Search & Scraping Agent:**
   * Wykonuje równoległe zapytania za pomocą `Web/News Search Tool`.
   * Wykorzystuje **Abstrakcyjny Interfejs Dostawcy (AML Provider Interface)** gotowy pod wpięcie w przyszłości baz World-Check/Dow Jones.

4. **Subagent 3: Name Disambiguation & Entity Matcher Agent:**
   * Eliminator fałszywych alarmów (*False Positives*).
   * Analizuje kontekst znalezionych artykułów i wylicza **Entity Match Confidence** (0.0 – 1.0) na podstawie porównania wieku, kraju, stanowiska, branży i powiązań.

5. **Subagent 4: KYC Risk Scoring & Dossier Agent:**
   * Kalkuluje zbiorczy **KYC Risk Score** (0–100) na podstawie matrycy ważonej.
   * Buduje ustrukturyzowany raport w formacie Markdown z interaktywnymi tabelami i aktywnym **Audit Trail**.

---

## 5. Algorytm Oceny Ryzyka (KYC Risk Scoring Matrix)

### Wzór Kalkulacyjny:
$$\text{Raw Score} = (0.30 \times S) + (0.25 \times P) + (0.30 \times AM) + (0.15 \times J)$$
$$\text{Final KYC Risk Score} = \text{Raw Score} \times \text{Match Confidence}$$

### Składowe Risk Score:
* **Sanctions Score ($S$ – Waga 30%):** `0` = brak | `100` = wpis na listach sankcyjnych (UN/EU/OFAC/UK/KAS).
* **Adverse Media Severity ($AM$ – Waga 30%):** `0` = brak | `30` = spory cywilne | `70` = zarzuty oszustw/nadużyć | `100` = pranie pieniędzy (AML), przestępczość zorganizowana.
* **PEP Status Score ($P$ – Waga 25%):** `0` = brak | `50` = były PEP / lokalny | `100` = aktywny PEP szczebla krajowego.
* **Jurisdiction Risk ($J$ – Waga 15%):** Ocena jurysdykcji wg klasyfikacji FATF/UE.
* **Match Confidence Multiplier (0.0 – 1.0):** Ocena pewności tożsamości wyliczona przez Disambiguation Agenta.

### Tabela Klasyfikacji Ryzyka:

| KYC Risk Score | Kategoria | Rekomendowana Akcja |
| :--- | :--- | :--- |
| **0 – 24** | 🟢 **LOW RISK** | Pozwolenie na automatyczne przejście (Straight-Through Processing) |
| **25 – 54** | 🟡 **MEDIUM RISK** | Standardowa weryfikacja analityka |
| **55 – 79** | 🟠 **HIGH RISK** | Wzmocniona Należyta Staranność (EDD - Enhanced Due Diligence) |
| **80 – 100** | 🔴 **CRITICAL RISK** | Natychmiastowa eskalacja do MLRO / Odmowa rejestracji |

---

## 6. Schemat Śladu Audytowego (Audit Trail JSON Schema)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "analysis_id": { "type": "string" },
    "timestamp": { "type": "string", "format": "date-time" },
    "entity_input": {
      "type": "object",
      "properties": {
        "entity_type": { "type": "string", "enum": ["INDIVIDUAL", "CORPORATE"] },
        "name": { "type": "string" },
        "country": { "type": "string" },
        "registration_id_or_pesel": { "type": "string" },
        "role_or_industry": { "type": "string" }
      },
      "required": ["entity_type", "name"]
    },
    "kyc_score": {
      "type": "object",
      "properties": {
        "final_score": { "type": "integer", "minimum": 0, "maximum": 100 },
        "rating": { "type": "string", "enum": ["LOW_RISK", "MEDIUM_RISK", "HIGH_RISK", "CRITICAL_RISK"] },
        "match_confidence": { "type": "number", "minimum": 0.0, "maximum": 1.0 }
      }
    },
    "sub_scores": {
      "type": "object",
      "properties": {
        "pep_score": { "type": "integer" },
        "sanctions_score": { "type": "integer" },
        "adverse_media_score": { "type": "integer" },
        "jurisdiction_score": { "type": "integer" }
      }
    },
    "evidence_sources": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "title": { "type": "string" },
          "url": { "type": "string" },
          "publisher": { "type": "string" },
          "relevance_score": { "type": "number" },
          "snippet": { "type": "string" }
        }
      }
    },
    "analyst_action": {
      "type": "object",
      "properties": {
        "status": { "type": "string", "enum": ["PENDING", "APPROVED", "REJECTED", "ESCALATED"] },
        "notes": { "type": "string" }
      }
    }
  }
}
```
