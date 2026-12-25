import os
import streamlit as st
from sarvamai import SarvamAI

INDIC_LANGUAGES = {
    "English Only": ("en-IN", "English"),
    "English + Telugu (తెలుగు)": ("te-IN", "Telugu"),
    "English + Hindi (हिन्दी)": ("hi-IN", "Hindi"),
    "English + Tamil (தமிழ்)": ("ta-IN", "Tamil"),
    "English + Kannada (ಕನ್ನಡ)": ("kn-IN", "Kannada"),
    "English + Malayalam (മലയാളം)": ("ml-IN", "Malayalam"),
    "English + Marathi (मराठी)": ("mr-IN", "Marathi"),
    "English + Bengali (বাংলা)": ("bn-IN", "Bengali"),
    "English + Gujarati (ગુજરાતી)": ("gu-IN", "Gujarati"),
    "English + Punjabi (ਪੰਜਾਬੀ)": ("pa-IN", "Punjabi"),
    "English + Odia (ଓଡ଼ିଆ)": ("od-IN", "Odia"),
}


def _get_client() -> SarvamAI | None:
    """Safely initializes SarvamAI client from Streamlit Secrets or environment."""
    api_key = ""
    try:
        api_key = st.secrets.get("SARVAM_API_KEY", "")
    except Exception:
        pass
    if not api_key:
        api_key = os.environ.get("SARVAM_API_KEY", "")
    if not api_key:
        return None
    return SarvamAI(api_subscription_key=api_key)


@st.cache_data(ttl=3600, show_spinner=False)
def translate_bilingual(question: str, lang_code: str) -> str:
    """1) Sarvam Translate: Returns cached Indian language translation."""
    if lang_code == "en-IN":
        return ""
    client = _get_client()
    if not client:
        return ""
    try:
        res = client.text.translate(
            input=question,
            source_language_code="en-IN",
            target_language_code=lang_code,
            model="sarvam-translate:v1",
        )
        return res.translated_text
    except Exception:
        return ""


@st.cache_data(ttl=3600, show_spinner=False)
def get_ai_solution(question: str, answer: str, lang_name: str) -> str:
    """2) Sarvam-105B: On-demand 2-line step-by-step explanation."""
    client = _get_client()
    if not client:
        return "Add SARVAM_API_KEY in Streamlit Secrets to enable AI Tutor."
    try:
        prompt = (
            f"Solve '{question}' -> Answer: '{answer}'. "
            f"Explain the steps in 2 very short lines using simple {lang_name} mixed with English math terms."
        )
        res = client.chat.completions_v2(
            model="sarvam-105b",
            messages=[{"role": "user", "content": prompt}],
        )
        return res.choices[0].message.content
    except Exception as e:
        return f"Tutor unavailable: {e}"


@st.cache_data(ttl=3600, show_spinner=False)
def speak_text_b64(text: str, lang_code: str) -> str | None:
    """3) Bulbul TTS: Generates compact base64 WAV audio only when clicked."""
    client = _get_client()
    if not client:
        return None
    try:
        res = client.text_to_speech.convert(
            text=text[:250],
            target_language_code=lang_code,
            model="bulbul:v4-flash",
        )
        return res.audios[0] if getattr(res, "audios", None) else None
    except Exception:
        return None
