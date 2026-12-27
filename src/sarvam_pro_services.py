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


@st.cache_data(show_spinner="Parsing exam PDF with Sarvam Document AI...")
def parse_pdf_to_questions(pdf_bytes: bytes, filename: str) -> list[dict]:
    """Extracts MCQs/exam questions from any PDF with automatic page-limit fallback."""
    client = get_client()
    extracted_text = ""

    # 1. Trim large PDFs to first 10 pages if pypdf is installed
    trimmed_bytes = pdf_bytes
    try:
        from pypdf import PdfReader, PdfWriter

        reader = PdfReader(io.BytesIO(pdf_bytes))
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
            poll_interval=2.5,
        )
    except Exception:
        # 3. Fallback: Pure-Python PDF text stream extractor if PDF exceeds 20 pages without pypdf
        import re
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

    # 4. Structure into Arena question cards via Sarvam-105B
    prompt = (
        "Extract up to 10 exam questions, MCQs, or STEM problems and their exact short answers from this text. "
        "If answer keys are missing, determine the correct short answer yourself. "
        "Return ONLY a valid JSON list of objects with keys: 'question', 'answer', 'hint'.\n\n"
        f"{extracted_text[:6000]}"
    )
    chat_res = client.chat.completions(
        model="sarvam-105b",
        messages=[
            {
                "role": "system",
                "content": "You are a JSON extractor. Output ONLY a valid JSON array. No markdown, no explanation.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=2048,
    )
    msg = chat_res.choices[0].message
    raw = (getattr(msg, "content", None) or getattr(msg, "reasoning_content", None) or "").strip()

    start = raw.find("[")
    end = raw.rfind("]") + 1
    if start != -1 and end > start:
        try:
            parsed = json.loads(raw[start:end])
            if isinstance(parsed, list) and parsed:
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback: Split extracted PDF lines into question cards if model output wasn't strict JSON
    import re
    blocks = re.split(r"\n(?=\d+[\.\)]\s)", extracted_text.strip())
    fallback_qs = []
    for blk in blocks:
        clean_blk = " ".join(blk.split())
        if len(clean_blk) > 15:
            fallback_qs.append(
                {
                    "question": clean_blk[:350],
                    "answer": "Verify with AI Tutor",
                    "hint": "Review the options or key terms in the question.",
                }
            )
        if len(fallback_qs) >= 10:
            break

    if fallback_qs:
        return fallback_qs

    raise ValueError("Could not structure questions from this PDF. Please try another exam PDF.")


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
    threshold: float = 0.75,
) -> tuple[bool, float]:
    """Uses Sarvam Prism (~44ms) to verify if spoken text matches the solution."""
    client = get_client()
    decision = client.decisions.create(
        model="sarvam-prism",
        prompt=(
            f"Question: {question}\n"
            f"Correct Answer: {expected_answer}\n"
            f"Student Spoken Answer: {spoken_text}\n"
            "Does the student's spoken answer mathematically or factually match the correct answer?"
        ),
        choices=["yes", "no"],
    )
    top_choice = decision.choice
    confidence = decision.confidence
    return (top_choice == "yes" and confidence >= threshold), confidence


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
