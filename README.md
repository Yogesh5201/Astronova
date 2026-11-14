<div align="center">

<img src="docs/screenshots/icon.jpg" alt="Astrova Logo" width="120" style="border-radius: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.3);" />

# Astrova (Astronova)

### **Next-Gen Deterministic Vedic Astrology Engine & AI-Grounded Interpreter**

*Calculate precisely. Explain clearly. Personalize deeply. Never invent.*

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React Native](https://img.shields.io/badge/React_Native-Expo-61DAFB.svg?logo=react&logoColor=black)](https://reactnative.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178C6.svg?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Swiss Ephemeris](https://img.shields.io/badge/Ephemeris-Swiss_Ephemeris-orange.svg)](https://www.astro.com/swisseph/)
[![Gemini 2.5 Flash](https://img.shields.io/badge/AI_Engine-Gemini_2.5_Flash-8E75C2.svg?logo=googlegemini&logoColor=white)](https://deepmind.google/technologies/gemini/)

[Explore Architecture](docs/ARCHITECTURE.md) • [Data Model](docs/DATA_MODEL.md) • [API Service](apps/api) • [Mobile Client](apps/mobile) • [Ephemeris Engine](services/ephemeris)

---

</div>

## 🌌 Overview

**Astrova** is a high-precision, offline-first Vedic Astrology (Jyotish) platform that bridges **rigorous astronomical mathematics** with **grounded Large Language Model reasoning**.

Most modern astrology applications suffer from two fatal flaws:
1. **Shallow Horoscopes:** Generic, non-individualized sun-sign blurbs that ignore the precision of divisional charts and sub-period timings.
2. **AI Hallucinations:** Generative AI models struggle with complex spherical trigonometry, planetary speeds, and nakshatra boundaries—frequently inventing degrees, fictional house placements, and invalid dasha sequences.

**Astrova draws an unbreachable wall between calculation and interpretation:**
* **The Deterministic Calculation Core:** Swiss Ephemeris (`pyswisseph`) serves as the single source of truth. It computes true planetary longitudes, ascendant degrees, house cusps, nakshatras, padas, and multi-tier Vimshottari Dashas with zero approximation.
* **The Grounded AI Interpreter:** Google’s Gemini 2.5 Flash operates strictly as an analytical synthesis engine. It is fed frozen, verified astronomical JSON data alongside atomic clock time-grounding, delivering dense, structured, fluff-free Jyotish consultations.
* **Offline Resilience:** If cloud access drops, an embedded local rule engine seamlessly takes over, providing immediate, verified astrological synthesis directly on the device.

---

## 📱 Mobile Experience & Showcase

<div align="center">

| 1. Natal Chart & Kundli | 2. Vimshottari Dashas | 3. Technical Breakdown |
|:---:|:---:|:---:|
| <img src="docs/screenshots/kundli_houses.png" width="250" alt="Natal Chart & Houses" /> | <img src="docs/screenshots/dashas_timeline.png" width="250" alt="Vimshottari Dasha Timeline" /> | <img src="docs/screenshots/dasha_breakdown.png" width="250" alt="Dasha Breakdown" /> |
| *Accurate house placements, signs, and planetary degrees* | *Interactive multi-tier dasha timeline (Maha/Antar)* | *Sub-period transitions, nakshatra lords & timing* |

| 4. Ask Astrova Query | 5. Grounded AI Insights | 6. 100% Mathematical Audit |
|:---:|:---:|:---:|
| <img src="docs/screenshots/ask_question_screen.png" width="250" alt="Ask Screen" /> | <img src="docs/screenshots/ai_interpretation_answer.png" width="250" alt="AI Interpretation" /> | <img src="docs/screenshots/astrological_accuracy_verdict.png" width="250" alt="Astrological Accuracy" /> |
| *Contextual questioning with pre-computed chart facts* | *Structured output: Primary Windows, House Activation & Strengths* | *Independently audited: 100% mathematically spot-on dates & aspects* |

</div>

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["Client Layer (Expo / React Native / TypeScript)"]
        UI["Astrova Mobile App"]
        LocalStore["Local-First SQLite / Secure Store\n(Zero Cloud Tracking)"]
        LocalRAG["Local Fallback Engine\n(Offline Rule Synthesis)"]
        UI <--> LocalStore
        UI -. Fallback .-> LocalRAG
    end

    subgraph API ["Gateway Layer (FastAPI / Stateless)"]
        Gateway["FastAPI Gateway (/api/v1)"]
        ContractValidator["@astrova/core Contract Validator"]
        Gateway <--> ContractValidator
    end

    subgraph DeterministicEngine ["Deterministic Calculation Engine (Python / pyswisseph)"]
        SwissEph["Swiss Ephemeris (.se1 Files)"]
        MathCore["Astronomical Coordinate Transformer"]
        DashaCalc["Vimshottari Dasha Engine (Maha/Antar/Pratyantar)"]
        VargaCalc["Divisional Chart Generators (D1 - D60)"]
        
        SwissEph --> MathCore
        MathCore --> DashaCalc
        MathCore --> VargaCalc
    end

    subgraph AIEngine ["Reasoning & Synthesis Layer"]
        PromptEngine["Grounded Prompt Injector\n(Real-Time Date + Frozen Chart JSON)"]
        Gemini["Google Gemini 2.5 Flash / OpenAI Engine"]
        PromptEngine --> Gemini
    end

    UI -->|"1. Submit Birth Data (Lat/Lon/UTC)"| Gateway
    Gateway -->|"2. Invoke Ephemeris Core"| MathCore
    VargaCalc & DashaCalc -->|"3. Frozen StructuredChart JSON"| Gateway
    Gateway -->|"4. Pass Verified JSON + User Prompt"| PromptEngine
    Gemini -->|"5. Structured Analytical Reading"| Gateway
    Gateway -->|"6. Render Streamlined Blueprint"| UI
```

---

## ⚡ Core Features

### 1. 📐 Mathematical Precision Core
* **Swiss Ephemeris Foundation:** Powered by `pyswisseph`, using high-precision astronomical ephemerides with zero reliance on simplified approximations.
* **Accurate Cusps & Ascendant (Lagna):** Computes topocentric and geocentric coordinates across multiple house systems (Equal, Placidus, Sripati, Whole Sign).
* **Complete Divisional Charts (Vargas):** Full computation of Shodashvarga (D1 Rashi, D9 Navamsha, D10 Dashamsha, D7 Saptamsha, etc.) including planetary dignities (exaltation, debilitation, moolatrikona, own sign).
* **Vimshottari Dasha Calculation:** Precise dasha balance computed from the Moon's exact nakshatra degree at the millisecond of birth.

### 2. 🧠 Grounded AI Synthesis (Gemini 2.5 Flash)
* **Zero Hallucination Guarantee:** The AI model is strictly prohibited from calculating planetary positions or dates. It only interprets verified mathematical facts supplied in the payload.
* **Structured Analytical Blueprint:** Strips fluff and disclaimers. Answers are structured cleanly:
  * `PRIMARY WINDOW: [Month Year - Month Year]`
  * `HOUSE ACTIVATION: [Planetary Lords, Aspects, Yogas]`
  * `SECONDARY / LONG-TERM PHASE`
  * `KEY STRENGTHS & POINTS TO MANAGE`
* **Real-Time Temporal Grounding:** Injects atomic UTC clock data directly into the system prompt to eliminate chronological hallucinations (e.g., predicting past years as future events).
* **Immediate Priority Logic:** Automatically prioritizes immediate upcoming windows (1–2 years) before analyzing multi-year career consolidation cycles.

### 3. 🛡️ Offline-First & Private by Design
* **Local-First Persistence:** Birth profiles and chart calculations are stored directly on the user's device via SQLite and secure local storage. No centralized database, accounts, or telemetry.
* **Offline Fallback Engine:** If an internet connection is unavailable or the API is cold, the client automatically renders structured explanations using local rule-based templates.
* **Fast-Path Geocoding:** Instant lookup optimizations for Indian and global cities with automatic timezone resolution (`Asia/Kolkata` fast-pathing).

---

## 📂 Repository Layout

```
astronova/
├── services/
│   └── ephemeris/               # Authoritative astronomical calculation service (Python)
│       ├── astrova_ephemeris/   # Core engine: coordinates, sidereal, vargas, dashas
│       ├── scripts/             # verify_engine.py, inspect_chart.py, generate_fixtures.py
│       ├── tests/               # Unit, property, and golden regression suites
│       └── fixtures/            # Two-stage verification fixtures
├── packages/
│   └── core/                    # @astrova/core — TypeScript runtime contract validator
│       ├── src/                 # Type definitions & runtime schema guards
│       └── tests/               # Cross-language agreement tests (Node vs Python)
├── apps/
│   ├── api/                     # Stateless FastAPI HTTP Gateway
│   │   ├── app/
│   │   │   ├── ai/              # Grounded prompt injector, interpreter, token manager
│   │   │   ├── routes/          # /api/v1/charts, /api/v1/ask, /health
│   │   │   └── services/        # Engine bridge and JSON serialization
│   │   └── tests/               # Pure contract, mock, and integration test suites
│   └── mobile/                  # Expo + React Native mobile application
│       ├── app/                 # Expo Router screens (Tabs, Charts, Profile, Ask)
│       ├── src/                 # Local-first repositories, theme, UI components
│       └── assets/              # App icons, splash screens, visual branding
└── docs/                        # Architecture specs, data model, and screenshots
    ├── ARCHITECTURE.md          # Architectural boundary and contract definitions
    ├── DATA_MODEL.md            # StructuredChart schema documentation
    └── screenshots/             # High-resolution UI showcase images
```

---

## 🔬 The Two-Stage Verification Strategy

Astrova employs a cross-language validation harness:

1. **Python `report_contract.py`:** Defines the frozen data structure of a complete Vedic report.
2. **TypeScript `@astrova/core`:** Re-implements that validator identically in TypeScript.
3. **Cross-Language Agreement Test:** Both validators are run against a suite of 57 golden test fixtures. A single byte of disagreement fails CI immediately.
4. **Hard-Fail Principle:** If ephemeris data files are missing or corrupted, the calculation engine refuses to guess, fail silently, or interpolate approximations. It raises explicit errors.

---

## 🚀 Quick Start Guide

### Prerequisites
* **Python:** 3.11 or newer
* **Node.js:** v18.0.0 or newer
* **Package Manager:** `npm` or `yarn`

---

### 1. Ephemeris Service Setup
```bash
cd services/ephemeris

# Install dependencies (pyswisseph, tzdata)
pip install -r requirements.txt

# Run offline unit and property tests
python tests/run_tests.py

# Optional: Provision Swiss Ephemeris data files and verify
export ASTROVA_EPHE_PATH=/path/to/ephe     # On Windows: set ASTROVA_EPHE_PATH=C:\ephe
python scripts/verify_engine.py            # Prints "ENGINE VERIFIED" on success
```

---

### 2. FastAPI Gateway & AI Setup
```bash
cd apps/api

# Install dependencies
pip install -r requirements.txt

# Configure Environment Variables
# Copy .env.example or create .env:
ASTROVA_AI_API_KEY="your-gemini-or-openai-api-key"
ASTROVA_AI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
ASTROVA_AI_MODEL="gemini-2.5-flash"

# Start the development server
uvicorn app.main:app --reload --port 8000
```
Visit `http://localhost:8000/docs` for the interactive Swagger API documentation.

---

### 3. Mobile App (Expo & React Native)
```bash
cd apps/mobile

# Install dependencies
npm install

# Start the Expo development server
npx expo start
```
Scan the QR code with **Expo Go** on Android/iOS, or press `a` to run on an Android emulator.

---

## ⚙️ Environment Variables Reference

| Variable | Description | Default |
|:---|:---|:---|
| `ASTROVA_AI_API_KEY` | API Key for Gemini or OpenAI-compatible service | `None` (Required for AI) |
| `ASTROVA_AI_BASE_URL` | Base URL for LLM provider (supports Google AI Studio & OpenAI) | `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `ASTROVA_AI_MODEL` | Target LLM model name | `gemini-2.5-flash` |
| `ASTROVA_EPHE_PATH` | Path to Swiss Ephemeris `.se1` orbital files | System Default |

---

## 📜 API Specification

### Calculate Chart
```http
POST /api/v1/charts
Content-Type: application/json

{
  "name": "Arjun",
  "year": 2004,
  "month": 8,
  "day": 15,
  "hour": 14,
  "minute": 30,
  "second": 0,
  "latitude": 28.6139,
  "longitude": 77.2090,
  "timezone": "Asia/Kolkata",
  "ayanamsa": "lahiri"
}
```

### Ask Grounded Astrological Question
```http
POST /api/v1/ask
Content-Type: application/json

{
  "structured_chart": { ... },
  "message": "When will I get campus placement?"
}
```

**Response Format:**
```json
{
  "response": "PRIMARY WINDOW: July 2026 - December 2026\n\nHOUSE ACTIVATION:\n- You are in Ketu Mahadasha, Mars Antardasha. Mars is in the 11th house of gains ruling the 9th house of fortune...\n\nSECONDARY PHASE: January 2028 - January 2030\n- Ketu-Jupiter/Saturn phase consolidating career stability..."
}
```

---

## ⚖️ License & Acknowledgements

* **Ephemeris Engine:** Licensed under **GNU AGPLv3** (inherited from Swiss Ephemeris). Commercial distribution requires a Swiss Ephemeris Commercial License from Astrodienst AG.
* **Application Code & Mobile Client:** AGPL-3.0-or-later.
* **Acknowledgements:**
  * [Astrodienst AG](https://www.astro.com/) for the Swiss Ephemeris calculation libraries.
  * [Google DeepMind](https://deepmind.google/) for the Gemini 2.5 Flash reasoning capabilities.
  * The Expo & React Native community for the cross-platform toolchain.

---

<div align="center">
<b>Astrova — Precision Vedic Astronomy Meets Modern AI.</b><br>
Built with precision by Yogesh Kumar
</div>
