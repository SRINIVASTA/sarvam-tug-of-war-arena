# 🪢 Sarvam Tug-of-War Maths & Engineering Arena

An interactive, multilingual split-screen STEM competition arena built with **Python**, **Streamlit**, and **Sarvam AI** for the **Sarvam Year-End Hackathon 2026**. Two teams compete head-to-head on a 3D perspective stadium canvas across **18 Indian academic & competitive tracks** in **English + 10 Indian Languages**.

## About

Built and maintained by **T A Srinivas (Srinivasta)** at **Tanakala AI Solutions**, this platform turns classroom and exam practice into an active team battle across Mobile, Tablet, Laptop, and Smartboard screens.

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
