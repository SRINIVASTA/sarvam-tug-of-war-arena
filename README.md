# 🪢 Sarvam Tug-of-War Maths & Engineering Arena

An interactive, multilingual split-screen STEM competition arena built with **Python**, **Streamlit**, and **Sarvam AI** for the **Sarvam Year-End Hackathon 2026**. Two teams compete head-to-head on a 3D perspective stadium canvas across **18 Indian academic & competitive tracks** in **English + 10 Indian Languages**.

## About

Built and maintained by **T A Srinivas ([@SRINIVASTA](https://github.com))** at **Tanakala AI Solutions**, this platform turns classroom and exam practice into an active team battle across Mobile, Tablet, Laptop, and Smartboard screens.

### Architecture & Workflow

```mermaid
flowchart TD
    subgraph User_Interface_Layer["User Interface Layer - Localhost 8501"]
        A["app.py - Split-Screen Streamlit Gateway"] e1@-->|"Voice or Touch Input"| B{"Arena Input Router"}
        V["src/voice_control.py - Web Speech API"] e2@-->|"Hands-Free Commands"| A
    end

    subgraph Problem_Engine_Layer["Problem Engine Layer - 18 Academic Tracks"]
        B e3@-->|"Select Stream & Difficulty"| C["src/engine.py - Parameterized Generator"]
        C e4@-->|"50+ Non-Repeating Questions"| D["Bilingual Question Card State"]
    end

    subgraph Sarvam_AI_Layer["Sarvam AI Integration Layer - Cached Wrappers"]
        D e5@-->|"Translate to 10 Indian Languages"| E["sarvam-translate:v1"]
        D e6@-->|"Read Question Aloud"| F["bulbul:v4-flash - Native TTS"]
        D e7@-->|"Request Step-by-Step Hint"| G["sarvam-105b - Bilingual AI Tutor"]
    end

    subgraph Arena_Rendering_Layer["3D Stadium & Telemetry Layer"]
        D e8@-->|"Team Answer & Rope Physics"| H["src/ui_components.py - 3D HTML5 Canvas"]
        E e9@-->|"Bilingual Text"| H
        F e10@-->|"Native Speaker Audio"| H
        G e11@-->|"Code-Mixed Explanation"| H
        H e12@-->|"Web Audio SFX & Score"| I{"Match Status"}
        I e13@-->|"Next Round"| C
        I e14@-->|"Match Complete"| J["CSV Telemetry & Results Export"]
    end

    e1@{ animate: true }
    e2@{ animate: true }
    e3@{ animate: true }
    e4@{ animate: true }
    e5@{ animate: true }
    e6@{ animate: true }
    e7@{ animate: true }
    e8@{ animate: true }
    e9@{ animate: true }
    e10@{ animate: true }
    e11@{ animate: true }
    e12@{ animate: true }
    e13@{ animate: true }
    e14@{ animate: true }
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
