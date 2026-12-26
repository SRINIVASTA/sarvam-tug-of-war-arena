# 🪢 Sarvam Tug-of-War Maths & Engineering Arena

An interactive, multilingual split-screen STEM competition arena built with **Python**, **Streamlit**, and **Sarvam AI** for the **Sarvam Year-End Hackathon 2026**. Two teams compete head-to-head on a 3D perspective stadium canvas across **18 Indian academic & competitive tracks** in **English + 10 Indian Languages**.

## Live Links & Demo

- **Live App:** [Launch Sarvam Tug-of-War Arena](https://sarvam-tug-of-war-arena-xomwrmpdfaehkunvkyfizy.streamlit.app/)
- **Supported Languages (10):** Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia

### Watch the Demo Walkthrough
[![Watch Sarvam Tug-of-War Arena Demo](https://img.youtube.com/vi/U-Uhpo4_A_c/hqdefault.jpg)](https://youtu.be/U-Uhpo4_A_c)

## About

Built and maintained by **T A Srinivas ([@SRINIVASTA](https://github.com))** at **Tanakala AI Solutions** for the **Sarvam Year-End Hackathon 2026** (Dec 25–30). This platform turns classroom and exam practice into an active team battle across Mobile, Tablet, Laptop, and Smartboard screens.

<p align="center">
  <img src="assets/desktop.png" alt="Sarvam Tug-of-War Arena Desktop Interface" width="85%">
</p>

<p align="center">
  <img src="assets/hackathon-badge.png" alt="Sarvam Year-End Hackathon Participant Badge" width="260">
</p>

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

## Key Capabilities & Sarvam AI Integrations

- **Sarvam Translate (`sarvam-translate:v1`)**: Translates questions on the fly into Telugu, Hindi, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, and Odia for bilingual display.
- **Bulbul v4 Flash (`bulbul:v4-flash`)**: Reads questions aloud (`🔊 Read`) using native Indian speaker voices (`kavitha_te_narration`, `shruti_hi_edtech`, `gokul_ta_narration`, `suchitra_kn_narration`, `payal_en_edtech`).
- **Sarvam-105B (`sarvam-105b`)**: Provides an on-demand bilingual AI Tutor (`💡 AI Step`) that explains step-by-step solutions in simple code-mixed Indian languages and English.
- **3D Perspective Stadium & Hands-Free Control**: Combines a dark-mode split-screen battle UI, HTML5 Canvas rope physics, Web Audio sound effects, Web Speech API voice commands, and CSV match telemetry export.

## 18 Curriculum & Competitive Tracks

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
│   └── hackathon-badge.png     # Official Sarvam Hackathon participant badge├── src/
│   ├── engine.py               # Parameterized problem generator (50+ questions/track)
│   ├── sarvam_services.py      # Cached wrappers for Translate, Bulbul v4 TTS & Sarvam-105B
│   ├── ui_components.py        # Responsive dark-mode CSS, 3D HTML5 Canvas & Web Audio SFX
│   └── voice_control.py        # Hands-free Web Speech API voice controller
├── tests/
│   └── test_engine.py          # Automated pytest suite for tracks, 3D arena & fallbacks
├── .gitignore
├── LICENSE                     # MIT License
├── README.md
├── app.py                      # Main split-screen Streamlit arena & CSV telemetry export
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
