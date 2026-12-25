# 🪢 Sarvam Tug-of-War Maths & Engineering Arena

An interactive, multilingual split-screen STEM competition arena built with **Python**, **Streamlit**, and **Sarvam AI** for the **Sarvam Year-End Hackathon 2026**. Two teams compete head-to-head on a 3D perspective stadium canvas across **18 Indian academic & competitive tracks** in **English + 10 Indian Languages**.

## About

Built and maintained by **T A Srinivas ([@SRINIVASTA](https://github.com))** at **Tanakala AI Solutions**, this platform turns classroom and exam practice into an active team battle across Mobile, Tablet, Laptop, and Smartboard screens.

## Architecture & Match Flow

```mermaid
flowchart LR
    A["👩‍🎓 Split-Screen Teams<br/>(Touch + voice_control.py)"] e1@==> B["🖥️ app.py<br/>(Streamlit Gateway)"]
    B e2@==> C["🧮 src/engine.py<br/>(18 STEM Tracks)"]
    C e3@==> D["🤖 src/sarvam_services.py<br/>(Translate · Bulbul v4 · 105B)"]
    D e4@==> E["🏟️ src/ui_components.py<br/>(3D Canvas & Web Audio)"]
    E e5@==> F["🏆 Live Rope Pull<br/>& CSV Telemetry"]

    e1@{ animate: true }
    e2@{ animate: true }
    e3@{ animate: true }
    e4@{ animate: true }
    e5@{ animate: true }

    style A fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc
    style B fill:#0f172a,stroke:#818cf8,stroke-width:2px,color:#f8fafc
    style C fill:#0f172a,stroke:#34d399,stroke-width:2px,color:#f8fafc
    style D fill:#0f172a,stroke:#fbbf24,stroke-width:2px,color:#f8fafc
    style E fill:#0f172a,stroke:#f472b6,stroke-width:2px,color:#f8fafc
    style F fill:#0f172a,stroke:#a78bfa,stroke-width:2px,color:#f8fafc
    linkStyle default stroke:#38bdf8,stroke-width:3px
```

## Sarvam AI Integrations

- **Sarvam Translate (`sarvam-translate:v1`)**: Translates questions on the fly into Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, and Odia for bilingual display.
- **Bulbul v4 Flash (`bulbul:v4-flash`)**: Reads questions aloud (`🔊 Read`) using native Indian speaker voices (`kavitha_te_narration`, `shruti_hi_edtech`, `gokul_ta_narration`, `suchitra_kn_narration`, `payal_en_edtech`).
- **Sarvam-105B (`sarvam-105b`)**: Provides an on-demand bilingual AI Tutor (`💡 AI Step`) that explains step-by-step solutions in simple code-mixed Indian languages and English.

## Modules in This Repo

- `app.py`: Split-screen Streamlit interface, bilingual question cards, match telemetry, and CSV export.
- `src/engine.py`: Parameterized problem generator covering 18 tracks (50+ unique non-repeating questions per track).
- `src/sarvam_services.py`: Cached wrappers for Sarvam Translate, Bulbul v4 Flash TTS, and Sarvam-105B explanations.
- `src/ui_components.py`: Responsive dark-mode CSS, 3D HTML5 Canvas arena with Web Audio sound effects, and header/footer bars.
- `src/voice_control.py`: Hands-free Web Speech API voice controller for selecting streams, languages, read-aloud, AI hints, and answers.
- `tests/test_engine.py`: Automated pytest suite validating all 18 tracks, 3D arena rendering, and Sarvam fallback behavior.

## 18 Curriculum & Competitive Tracks

- **School & IQ**: Logical Reasoning & IQ, Class 1, Class 2–5, Class 6–8, Class 9–10
- **Intermediate (10+2)**: MPC, BiPC, MEC / CEC
- **Competitive Exams**: EAPCET / JEE, GATE, RRB / SSC / Banking Aptitude
- **B.Tech Branches**: CSE / IT, ECE / EEE, Mechanical, Civil, AI & Data Science
- **Bharat Specials**: Bilingual Real-Life Word Problems (UPI, GST, Travel) & Vedic Maths Tricks
