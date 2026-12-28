import os
import streamlit as st
from sarvamai import SarvamAI

# Maps display label -> (language_code, language_name, official Bulbul speaker ID)
INDIC_LANGUAGES = {
    "English Only": ("en-IN", "English", "anushka"),
    "English + Telugu (తెలుగు)": ("te-IN", "Telugu", "anushka"),
    "English + Hindi (हिन्दी)": ("hi-IN", "Hindi", "anushka"),
    "English + Tamil (தமிழ்)": ("ta-IN", "Tamil", "anushka"),
    "English + Kannada (ಕನ್ನಡ)": ("kn-IN", "Kannada", "anushka"),
    "English + Malayalam (മലയാളം)": ("ml-IN", "Malayalam", "anushka"),
    "English + Marathi (मराठी)": ("mr-IN", "Marathi", "anushka"),
    "English + Bengali (বাংলা)": ("bn-IN", "Bengali", "anushka"),
    "English + Gujarati (ગુજરાતી)": ("gu-IN", "Gujarati", "anushka"),
    "English + Punjabi (ਪੰਜਾਬੀ)": ("pa-IN", "Punjabi", "anushka"),
    "English + Odia (ଓଡ଼ିଆ)": ("od-IN", "Odia", "anushka"),
}


def _get_client() -> SarvamAI | None:
    """Safely initializes SarvamAI client with 90s timeout."""
    api_key = ""
    try:
        api_key = st.secrets.get("SARVAM_API_KEY", "")
    except Exception:
        pass
    if not api_key:
        api_key = os.environ.get("SARVAM_API_KEY", "")
    if not api_key:
        return None
    return SarvamAI(api_subscription_key=str(api_key).strip(), timeout=90)


@st.cache_data(ttl=3600, show_spinner=False)
def translate_bilingual(question: str, lang_code: str) -> str:
    """1) Sarvam Translate / Mayura: Returns cached Indian language translation."""
    if lang_code == "en-IN" or not question:
        return ""
    client = _get_client()
    if not client:
        return ""
    for candidate_model in ("mayura:v1", "sarvam-translate:v1"):
        try:
            res = client.text.translate(
                input=question[:950],
                source_language_code="en-IN",
                target_language_code=lang_code,
                model=candidate_model,
            )
            txt = getattr(res, "translated_text", "")
            if txt:
                return txt
        except Exception:
            continue
    return ""


@st.cache_data(ttl=3600, show_spinner=False)
def get_ai_solution(question: str, answer: str, lang_name: str) -> str:
    """2) Sarvam AI Tutor: On-demand 2-line step-by-step explanation."""
    client = _get_client()
    if not client:
        return "Add SARVAM_API_KEY in Streamlit Secrets to enable AI Tutor."
    prompt = (
        f"Solve '{question}' -> Answer: '{answer}'. "
        f"Explain the steps in 2 very short lines using simple {lang_name} mixed with English math terms."
    )
        last_err = None
    for candidate_model in ("sarvam-105b", "sarvam-105b-conversations"):
        try:
            res = client.chat.completions(
                model=candidate_model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
            )
            content = getattr(res.choices[0].message, "content", None)
            if content:
                return content
        except Exception as e:
            last_err = e
            continue
    return f"✅ Answer: **{answer}** *(Tutor note: {last_err})*"


@st.cache_data(ttl=3600, show_spinner=False)
def speak_text_b64(text: str, lang_code: str, speaker: str = "anushka") -> str | None:
    """3) Bulbul TTS: Fast live TTS with verified Indian speaker IDs."""
    client = _get_client()
    if not client or not text:
        return None
    attempts = [
        ("bulbul:v2", "anushka"),
        ("bulbul:v3", "priya"),
    ]
    for model_id, spk in attempts:
        try:
            res = client.text_to_speech.convert(
                text=text[:480],
                language_code=lang_code,
                model=model_id,
                speaker=spk,
            )
            if getattr(res, "audios", None):
                return res.audios[0]
        except Exception:
            continue
    return None
