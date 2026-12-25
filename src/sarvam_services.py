import os
import streamlit as st
from sarvamai import SarvamAI

# Maps display label -> (language_code, language_name, official Bulbul v4 speaker ID)
INDIC_LANGUAGES = {
    "English Only": ("en-IN", "English", "payal_en_edtech"),
    "English + Telugu (తెలుగు)": ("te-IN", "Telugu", "kavitha_te_narration"),
    "English + Hindi (हिन्दी)": ("hi-IN", "Hindi", "shruti_hi_edtech"),
    "English + Tamil (தமிழ்)": ("ta-IN", "Tamil", "gokul_ta_narration"),
    "English + Kannada (ಕನ್ನಡ)": ("kn-IN", "Kannada", "suchitra_kn_narration"),
    "English + Malayalam (മലയാളം)": ("ml-IN", "Malayalam", "payal_en_edtech"),
    "English + Marathi (मराठी)": ("mr-IN", "Marathi", "mrunal_mr_narration"),
    "English + Bengali (বাংলা)": ("bn-IN", "Bengali", "bimal_bn_suspense"),
    "English + Gujarati (ગુજરાતી)": ("gu-IN", "Gujarati", "payal_en_edtech"),
    "English + Punjabi (ਪੰਜਾਬੀ)": ("pa-IN", "Punjabi", "harpreet_pa_narration"),
    "English + Odia (ଓଡ଼ିଆ)": ("od-IN", "Odia", "payal_en_edtech"),
}


def _get_client() -> SarvamAI | None:
    """Safely initializes SarvamAI client with 90s timeout per SDK best practices."""
    api_key = ""
    try:
        api_key = st.secrets.get("SARVAM_API_KEY", "")
    except Exception:
        pass
    if not api_key:
        api_key = os.environ.get("SARVAM_API_KEY", "")
    if not api_key:
        return None
    return SarvamAI(api_subscription_key=api_key, timeout=90)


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
def speak_text_b64(text: str, lang_code: str, speaker: str = "payal_en_edtech") -> str | None:
    """3) Bulbul v4 Flash: Fast live TTS with native Indian speaker IDs."""
    client = _get_client()
    if not client:
        return None
    try:
        res = client.text_to_speech.convert(
            text=text[:480],
            language_code=lang_code,
            model="bulbul:v4-flash",
            speaker=speaker,
        )
        return res.audios[0] if getattr(res, "audios", None) else None
    except Exception:
        return None
