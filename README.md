# 🪢 Sarvam Tug-of-War Maths & Engineering Arena

An interactive, multilingual STEM & exam competition arena built with **Python**, **Streamlit**, and **11 Sarvam AI Models** for the **Sarvam Year-End Hackathon 2026**. Two teams compete head-to-head on a 3D perspective stadium canvas in **English + 10 Indian Languages** across three battle modes:

- **⚡ Classic Mode (18 Tracks):** Instant parameterized split-screen STEM & aptitude battles across Indian school, intermediate, B.Tech, and competitive exam tracks.
- **🚀 AI Pro Mode (11 Sarvam Models):** Custom exam PDF and camera screenshot battles with real-time Indian-language voice buzzers, sub-50ms AI answer verification, formal/colloquial translation, and a conversational bilingual AI tutor.
- **📱 2-Phone QR Room & Spectator Mode:** Instant QR-code multiplayer rooms where Player 1 joins as Team A, Player 2 scans to join Team B on a separate phone, and additional devices/smartboards watch live in Spectator Mode with 1.5-second synced 3D rope physics.

## Live Links & Demo

- **Live App:** [Launch Sarvam Tug-of-War Arena](https://sarvam-tug-of-war-arena-xomwrmpdfaehkunvkyfizy.streamlit.app/)
- **Supported Languages (10):** Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia

### Watch the Demo Walkthrough
[![Watch Sarvam Tug-of-War Arena Demo](https://img.youtube.com/vi/U-Uhpo4_A_c/hqdefault.jpg)](https://youtu.be/U-Uhpo4_A_c)

## About

Built and maintained by **T A Srinivas ([@SRINIVASTA](https://github.com))** at **Tanakala AI Solutions** for the **Sarvam Year-End Hackathon 2026** (Dec 25–30). This platform turns classroom, worksheet, and exam practice into an active team battle across Mobile, Tablet, Laptop, and Smartboard screens.

<p align="center">
  <img src="assets/desktop.png" alt="Sarvam Tug-of-War Arena Desktop Interface" width="85%">
</p>

<p align="center">
  <img src="assets/hackathon-badge.png" alt="Sarvam Year-End Hackathon Participant Badge" width="260">
</p>
### Architecture & Workflow

```mermaid
flowchart TD
    subgraph User_Interface_Layer["User Interface Layer - Tri-Mode Gateway"]
        A["app.py - Tri-Mode Streamlit Gateway"] e1@-->|"Select Battle Mode"| B{"Arena Mode Router"}
        V["src/voice_control.py - Web Speech API"] e2@-->|"Hands-Free Voice Commands"| A
    end

    subgraph Classic_Mode_Layer["Way 1: Classic Mode - 18 Academic Tracks"]
        B e3@-->|"⚡ Classic Mode"| C["src/engine.py - Parameterized Generator"]
        C e4@-->|"50+ Non-Repeating Questions"| D["Bilingual Question Card State"]
    end

    subgraph QR_Room_Layer["Way 2: 2-Phone QR Room & Spectator Sync"]
        B e21@-->|"📱 2-Phone QR Room"| Q1["src/multiplayer_rooms.py - QR & Room Store"]
        Q1 e22@-->|"Team A / Team B / Spectator Sync"| D
    end

    subgraph Pro_Mode_Layer["Way 3: AI Pro Mode - PDF, Image & Voice"]
        B e5@-->|"🚀 AI Pro Mode"| P1["src/pro_arena_mode.py - Multimodal Arena"]
        P1 e6@-->|"Upload Exam PDF / Photo"| P2["Sarvam Vision - Document AI"]
        P2 e7@-->|"Extract MCQs & Options"| D
        P1 e8@-->|"Team Voice Buzzer"| P3["Saaras v3 / v2 & Sarvam Dictate"]
        P3 e9@-->|"~44ms Grading"| P4["Sarvam Prism - Decisions API"]
    end

    subgraph Sarvam_AI_Layer["Sarvam AI Integration Layer - 11 Models"]
        D e10@-->|"Formal / Colloquial"| E["Sarvam Translate & Mayura"]
        D e11@-->|"Read Aloud & Voice Clone"| F["Bulbul v2 / v3 TTS"]
        D e12@-->|"AI Step & Tutor Chat"| G["Sarvam-105B & Conversations"]
    end

    subgraph Arena_Rendering_Layer["3D Stadium & Telemetry Layer"]
        D e13@-->|"Tap Answer & Rope Physics"| H["src/ui_components.py - 3D HTML5 Canvas"]
        P4 e14@-->|"Voice Score & Rope Pull"| H
        E e15@-->|"Bilingual Text"| H
        F e16@-->|"Native Speaker Audio"| H
        G e17@-->|"Code-Mixed Explanation"| H
        H e18@-->|"Web Audio SFX & Score"| I{"Match Status"}
        I e19@-->|"Next Round"| D
        I e20@-->|"Match Complete"| J["CSV Telemetry & Results Export"]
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
    e15@{ animate: true }
    e16@{ animate: true }
    e17@{ animate: true }
    e18@{ animate: true }
    e19@{ animate: true }
    e20@{ animate: true }
    e21@{ animate: true }
    e22@{ animate: true }
```

## Key Capabilities & Sarvam AI Integrations (11 Models)

- **Document AI (`Sarvam Vision` & `Document AI`)**: Parses uploaded exam PDFs (up to 50 MCQs) and single-problem camera screenshots into live bilingual battle rounds.
- **Speech-to-Text (`Saaras v3` / `v2` & `Sarvam Dictate`)**: Powers split-screen team voice buzzers across 10 Indian languages alongside structured long-answer dictation and code-mixed arena voice commands.
- **Sub-50ms Answer Verification (`Sarvam Prism`)**: Evaluates spoken student answers against expected solutions in ~44 ms via `decisions.create` to trigger real-time 3D rope pulls.
- **Dual-Style Translation (`Sarvam Translate` & `Mayura`)**: Translates questions on the fly into Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, and Odia—switching between formal academic translation and colloquial/code-mixed phrasing.
- **Native TTS & Voice Cloning (`Bulbul v2` / `v3` & `Content Studio APIs`)**: Reads questions aloud (`🔊 Read Aloud`) using native Indian speaker voices (`anushka`, `priya`, `abhilash`, `manisha`, `vidya`) with automatic model fallback and optional teacher voice cloning.
- **Conversational AI Tutor (`Sarvam-105B`, `105B Conversations` & `Token Factory`)**: Structures extracted PDF questions into JSON battle cards and powers both on-demand step-by-step hints (`💡 AI Step`) and an interactive post-round bilingual doubt-clearing chat drawer.
- **2-Phone QR Room, Spectator Mode & 3D Stadium**: Combines instant QR-code remote multiplayer (Team A host, Team B guest, and live dual-question Spectator view), dark-mode split-screen UI, HTML5 Canvas rope physics, Web Audio SFX, Web Speech voice commands, and CSV match telemetry export.

## 18 Curriculum & Competitive Tracks (Classic Mode)

- **School & IQ**: Logical Reasoning & IQ, Class 1, Class 2–5, Class 6–8, Class 9–10
- **Intermediate (10+2)**: MPC, BiPC, MEC / CEC
- **Competitive Exams**: EAPCET / JEE, GATE, RRB / SSC / Banking Aptitude
- **B.Tech Branches**: CSE / IT, ECE / EEE, Mechanical, Civil, AI & Data Science
- **Bharat Specials**: Bilingual Real-Life Word Problems (UPI, GST, Travel) & Vedic Maths Tricks

## Repository Structure

```text
sarvam-tug-of-war-arena/
├── .streamlit/
│   └── config.toml             # Streamlit UI theme & server settings
├── assets/
│   ├── desktop.png             # Split-screen 3D stadium UI screenshot
│   └── hackathon-badge.png     # Official Sarvam Hackathon participant badge
├── src/
│   ├── engine.py               # Parameterized problem generator (50+ questions/track)
│   ├── multiplayer_rooms.py    # QR code room invite & 1.5s synced multiplayer/spectator state
│   ├── pro_arena_mode.py       # AI Pro Mode UI, PDF/Image battle stage & voice buzzers
│   ├── sarvam_pro_services.py  # Wrappers for Document AI, Saaras, Prism, Mayura & 105B
│   ├── sarvam_services.py      # Cached wrappers for Classic Mode Translate, Bulbul & 105B
│   ├── ui_components.py        # Responsive dark-mode CSS, 3D HTML5 Canvas & Web Audio SFX
│   └── voice_control.py        # Hands-free Web Speech API voice controller
├── tests/
│   └── test_engine.py          # Automated pytest suite for tracks, 3D arena & fallbacks
├── .gitignore
├── LICENSE                     # MIT License
├── README.md
├── app.py                      # Tri-mode Streamlit gateway (Split-Screen, QR Room & AI Pro)
└── requirements.txt            # Python dependencies
```

## Installation & Local Setup

### 1. Clone the repository

```bash
git clone https://github.com
cd sarvam-tug-of-war-arena
```

### 2. Set up Python environment

```bash
# Create virtual environment
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file (or `.streamlit/secrets.toml`) in the root directory and add your Sarvam AI API key:

```env
SARVAM_API_KEY=your_actual_sarvam_api_key_here
```

### 4. Launch the application

```bash
streamlit run app.py
```

Open your browser and navigate to `http://localhost:8501`. *(To run the automated test suite, execute `pytest` in your terminal.)*

## License

This repository is licensed under the MIT License — Copyright (c) 2026 [SRINIVASTA](https://github.com/SRINIVASTA).

## Disclaimer

This project is built for educational practice, classroom gamification, and competitive exam preparation. Users should verify AI-generated step-by-step explanations and translations for academic accuracy.

## ⭐ Support & Contribution

If you clone, test, or build upon this repository, please consider giving it a **Star (⭐)** on GitHub—it helps others discover the project and supports continued development.

* **Found a bug or have an idea?** Open an [Issue](https://github.com).
* **Want to improve the code?** Feel free to **Fork** this repository and submit a Pull Request.
* **Lead Architect & Developer:** [T A Srinivas (Srinivasta)](https://github.com/SRINIVASTA)

### 🌐 Let’s Connect

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/srinivas-t-a-557637119/)
[![Kaggle](https://img.shields.io/badge/Kaggle-20BEFF?style=for-the-badge&logo=kaggle&logoColor=white)](https://www.kaggle.com/srinivasta)
[![Email](https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white)](mailto:tasrinivass@gmail.com)
[![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/SRINIVASTA)
[![Website](https://img.shields.io/badge/Website-000000?style=for-the-badge&logo=website&logoColor=white)](https://srinivasta.github.io)

💡 *Engineered with multilingual generative AI and real-time 3D canvas physics to transform STEM learning into an interactive team battle.*
