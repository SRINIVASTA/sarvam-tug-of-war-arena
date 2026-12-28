import io
import json
import os
import time
import urllib.request
import zipfile
import streamlit as st
from sarvamai import SarvamAI


def get_client() -> SarvamAI:
    api_key = os.getenv("SARVAM_API_KEY") or st.secrets.get("SARVAM_API_KEY")
    return SarvamAI(api_subscription_key=api_key)


def _doc_ai_parse_to_markdown(
    client: SarvamAI,
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    language: str = "en-IN",
    poll_interval: float = 2.5,
) -> str:
    """Runs Sarvam Document AI async job and returns concatenated Markdown."""
    job = client.doc_ai.parse(
        file=[(filename, io.BytesIO(file_bytes), mime_type)],
        language=language,
        output_format="md",
    )

    terminal_states = {"completed", "partially_completed", "failed", "rejected"}
    while True:
        status_res = client.doc_ai.get_status(job_id=job.job_id)
        if status_res.status in terminal_states:
            break
        time.sleep(poll_interval)

    if status_res.status not in ("completed", "partially_completed"):
        raise RuntimeError(f"Sarvam Document AI job ended with status: {status_res.status}")

    dl = client.doc_ai.get_download_url(job_id=job.job_id)
    with urllib.request.urlopen(dl.url) as resp, zipfile.ZipFile(io.BytesIO(resp.read())) as zf:
        md_files = sorted(name for name in zf.namelist() if name.endswith(".md"))
        return "\n\n".join(zf.read(name).decode("utf-8") for name in md_files)


def parse_pdf_to_questions(pdf_bytes: bytes, filename: str) -> list[dict]:
    """Extracts MCQs with options and answers from an uploaded PDF."""
    import re
    client = get_client()
    extracted_text = ""

    # 1. Trim large PDFs to first 10 pages & extract fast text backup if pypdf is installed
    trimmed_bytes = pdf_bytes
    pypdf_text = ""
    try:
        from pypdf import PdfReader, PdfWriter

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pypdf_text = "\n".join(page.extract_text() or "" for page in reader.pages[:15])
        if len(reader.pages) > 10:
            writer = PdfWriter()
            for page in reader.pages[:10]:
                writer.add_page(page)
            buf = io.BytesIO()
            writer.write(buf)
            trimmed_bytes = buf.getvalue()
    except Exception:
        pass

    # 2. Primary: Sarvam Document AI (Vision 2.1)
    try:
        extracted_text = _doc_ai_parse_to_markdown(
            client=client,
            file_bytes=trimmed_bytes,
            filename=filename,
            mime_type="application/pdf",
            language="en-IN",
            poll_interval=2.0,
        )
    except Exception:
        extracted_text = pypdf_text

    if not extracted_text.strip():
        # 3. Fallback: Pure-Python PDF text stream extractor
        import zlib
        chunks = []
        for stream in re.findall(rb"stream[\r\n]+(.*?)[\r\n]+endstream", pdf_bytes, flags=re.S):
            try:
                decompressed = zlib.decompress(stream)
                texts = re.findall(rb"\(([^()]{2,200})\)", decompressed)
                if texts:
                    chunks.append(" ".join(t.decode("latin-1", errors="ignore") for t in texts))
            except Exception:
                continue
        extracted_text = "\n".join(chunks)

    if not extracted_text.strip():
        raise ValueError("Could not extract readable text from this PDF. Try a smaller or clearer PDF.")

    # 4. Structure into MCQ cards with options via Sarvam-105B Conversations
    prompt = (
        "Extract up to 10 multiple-choice questions from the text below. Skip all titles, headings, and instructions. "
        "Return ONLY a valid JSON list of objects with these exact keys:\n"
        "- 'question': the question stem only\n"
        "- 'options': list of 4 option strings like ['A) ...', 'B) ...', 'C) ...', 'D) ...'] (or [] if open-ended)\n"
        "- 'answer': the exact correct option text (e.g. 'B) 1948')\n"
        "- 'hint': a short 1-sentence clue\n\n"
        f"{extracted_text[:7000]}"
    )
    chat_res = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content": "Output ONLY a raw JSON array. No markdown fences, no commentary."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=2500,
    )
    msg = chat_res.choices[0].message
    raw = (getattr(msg, "content", None) or "").strip()

    start = raw.find("[")
    end = raw.rfind("]") + 1
    if start != -1 and end > start:
        try:
            parsed = json.loads(raw[start:end])
            if isinstance(parsed, list) and parsed:
                return parsed
        except json.JSONDecodeError:
            pass

    # 5. Smart MCQ Regex Fallback (skips '## PART' headings and parses numbered Q + A/B/C/D options)
    clean_lines = [ln.strip() for ln in extracted_text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    joined = "\n".join(clean_lines)
    blocks = re.split(r"\n(?=(?:Q\.?\s*)?\d+[\.\)]\s)", joined)
    fallback_qs = []
    for blk in blocks:
        if not re.match(r"^(?:Q\.?\s*)?\d+[\.\)]\s", blk.strip()):
            continue
        opt_splits = re.split(r"\s+(?=[A-Da-d][\.\)]\s)", blk.strip())
        q_stem = opt_splits[0]
        opts = opt_splits[1:5] if len(opt_splits) > 1 else []
        fallback_qs.append(
            {
                "question": q_stem[:300],
                "options": opts,
                "answer": opts[0] if opts else "Verify with AI Tutor",
                "hint": "Eliminate incorrect options carefully.",
            }
        )
        if len(fallback_qs) >= 10:
            break

    if fallback_qs:
        return fallback_qs

    raise ValueError("Could not detect numbered questions in this PDF. Please try another exam PDF.")

def transcribe_team_voice(
    audio_bytes: bytes,
    lang_code: str = "te-IN",
    model: str = "saaras:v4",
    mode: str = "transcribe",
    keyterms: list[str] | None = None,
) -> str:
    """Transcribes spoken student answers using Saaras (v4 default, v3 fallback)."""
    client = get_client()
    kwargs = {
        "file": ("answer.wav", audio_bytes, "audio/wav"),
        "model": model,
        "language_code": lang_code,
        "mode": mode,
    }
    if keyterms:
        kwargs["keyterms"] = keyterms[:50]
    response = client.speech_to_text.transcribe(**kwargs)
    return response.transcript


def transcribe_dictate_structured(
    audio_bytes: bytes,
    lang_code: str = "hi-IN",
    output_rules: str = "",
) -> dict:
    """Uses Sarvam Dictate for long-form answers and optional JSON/rule extraction."""
    client = get_client()
    kwargs = {
        "file": ("dictation.wav", audio_bytes, "audio/wav"),
        "language_code": lang_code,
    }
    if output_rules:
        kwargs["output_rules"] = output_rules
    response = client.dictate.transcribe(**kwargs)
    return {
        "transcript": getattr(response, "transcript", ""),
        "output_text": getattr(getattr(response, "output", None), "text", ""),
    }


def verify_spoken_answer(
    question: str,
    expected_answer: str,
    spoken_text: str,
    threshold: float = 0.70,
) -> tuple[bool, float]:
    """Uses Sarvam Prism (~44ms) to verify if spoken text matches the solution."""
    client = get_client()
    response = client.decisions.create(
        model="sarvam-prism",
        state=(
            f"Question: {question}\n"
            f"Correct Answer: {expected_answer}\n"
            f"Student Spoken Answer (may be in English or an Indian language like 'Option B' / 'ఆప్షన్ బి'): {spoken_text}"
        ),
        questions={
            "is_match": {
                "type": "noul",
                "instructions": "Does the student's spoken answer match the correct answer or correct option letter?",
            }
        },
    )
    prob_yes = float(response.answers["is_match"].noul)
    return (prob_yes >= threshold), prob_yes

def generate_conversational_tutor_reply(
    messages: list[dict],
    model: str = "sarvam-105b-conversations",
) -> str:
    """Fast conversational AI Tutor turns after or between rounds."""
    client = get_client()
    res = client.chat.completions(model=model, messages=messages)
    msg = res.choices[0].message
    return getattr(msg, "content", None) or getattr(msg, "reasoning_content", None) or "Let's break this step by step!"


@st.cache_data(show_spinner=False)
def translate_with_model(
    text: str,
    target_language_code: str = "hi-IN",
    source_language_code: str = "en-IN",
    model: str = "sarvam-translate:v1",
    speaker_gender: str = "Female",
) -> str:
    """Supports formal Sarvam Translate (:v1) or colloquial Mayura (:v1) routing."""
    if not text or not text.strip():
        return ""

    # Normalize short names to exact API model IDs
    model_map = {
        "sarvam-translate": "sarvam-translate:v1",
        "mayura": "mayura:v1",
    }
    api_model = model_map.get(model, model)
    max_len = 950 if "mayura" in api_model else 1900

    client = get_client()
    try:
        res = client.text.translate(
            input=text[:max_len],
            source_language_code=source_language_code,
            target_language_code=target_language_code,
            speaker_gender=speaker_gender,
            model=api_model,
        )
        return res.translated_text
    except Exception:
        return text


def synthesize_speech_with_fallback(
    text: str,
    language_code: str = "hi-IN",
    speaker: str = "simran_en_customer",
    preferred_model: str = "bulbul:v4-flash",
    fallback_model: str = "bulbul:v3",
):
    """Synthesizes TTS with Bulbul v4 Flash and falls back to Bulbul v3 if needed."""
    client = get_client()
    try:
        return client.text_to_speech.convert(
            text=text,
            language_code=language_code,
            model=preferred_model,
            speaker=speaker,
        )
    except Exception:
        return client.text_to_speech.convert(
            text=text,
            language_code=language_code,
            model=fallback_model,
            speaker=speaker,
        )


def parse_cropped_problem_vision_3b(image_bytes: bytes, filename: str = "problem.png") -> str:
    """Lightweight OCR/vision helper for camera snaps via Sarvam Document AI."""
    client = get_client()
    ext = os.path.splitext(filename.lower())[1]
    mime_type = "image/jpeg" if ext in {".jpg", ".jpeg"} else "image/png"
    return _doc_ai_parse_to_markdown(
        client=client,
        file_bytes=image_bytes,
        filename=filename,
        mime_type=mime_type,
        language="en-IN",
        poll_interval=2.0,
    )


def submit_document_translation_job(pdf_bytes: bytes, filename: str, target_languages: list[str]):
    """Starts an async layout-preserving PDF translation job (beta)."""
    client = get_client()
    doc_translate = getattr(client, "document_translation", None) or getattr(client, "doc_translation", None)
    if doc_translate is None:
        raise AttributeError("Document translation client method is not exposed in this sarvamai SDK version.")
    return doc_translate.create_job(
        file=(filename, pdf_bytes, "application/pdf"),
        target_languages=target_languages[:12],
    )


def clone_teacher_voice(reference_audio_bytes: bytes, voice_name: str = "arena_host"):
    """Creates a saved voice ID from a short sample clip for instant voice cloning (beta)."""
    client = get_client()
    voices_api = getattr(client, "voices", None) or getattr(client, "voice_cloning", None)
    if voices_api is None:
        raise AttributeError("Voice cloning client method is not exposed in this sarvamai SDK version.")
    return voices_api.create(name=voice_name, file=("sample.wav", reference_audio_bytes, "audio/wav"))


def dub_clip_beta(media_bytes: bytes, filename: str, target_language: str):
    """Submits audio/video for beta dubbing/localization."""
    client = get_client()
    dubbing_api = getattr(client, "dubbing", None)
    if dubbing_api is None:
        raise AttributeError("Dubbing client method is not exposed in this sarvamai SDK version.")
    return dubbing_api.create(file=(filename, media_bytes), target_language=target_language)

def parse_arena_voice_command(audio_bytes: bytes, lang_code: str = "en-IN") -> dict:
    """Transcribes a spoken command via Saaras and maps it to a Pro Arena UI action."""
    client = get_client()
    transcript = transcribe_team_voice(audio_bytes, lang_code=lang_code, model="saaras:v4")
    if not transcript.strip():
        return {"action": "none", "value": "", "transcript": ""}

    prompt = (
        "Map the user's spoken arena command (which may be in English, Telugu, Hindi, Tamil, etc.) to ONE JSON object.\n"
        "Allowed actions:\n"
        "- {'action': 'set_language', 'value': '<one of: English Only, English + Telugu (తెలుగు), English + Hindi (हिन्दी), "
        "English + Tamil (தமிழ்), English + Kannada (ಕನ್ನಡ), English + Malayalam (മലയാളം), English + Marathi (मराठी), "
        "English + Bengali (বাংলা), English + Gujarati (ગુજરાતી), English + Punjabi (ਪੰਜਾਬੀ), English + Odia (ଓଡ଼ିଆ)>'}\n"
        "- {'action': 'set_questions', 'value': '<3, 5, 7, 10, 20, or 50>'}\n"
        "- {'action': 'reset_match', 'value': ''}\n"
        "- {'action': 'download_csv', 'value': ''}\n"
        "- {'action': 'open_upload', 'value': ''}\n"
        "- {'action': 'next_question', 'value': ''}\n"
        "- {'action': 'read_aloud', 'value': ''}\n"
        "- {'action': 'answer_alpha', 'value': '<spoken answer or option letter>'}\n"
        "- {'action': 'answer_omega', 'value': '<spoken answer or option letter>'}\n"
        "- {'action': 'none', 'value': ''}\n"
        f"Spoken command: {transcript}"
    )
    res = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content": "Output ONLY valid JSON with keys 'action' and 'value'."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.0,
        max_tokens=150,
    )
    raw = (getattr(res.choices[0].message, "content", None) or "").strip()
    start, end = raw.find("{"), raw.rfind("}") + 1
    try:
        parsed = json.loads(raw[start:end]) if start != -1 and end > start else {}
    except Exception:
        parsed = {}
    return {
        "action": parsed.get("action", "none"),
        "value": str(parsed.get("value", "")),
        "transcript": transcript,
    }

