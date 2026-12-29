import hashlib
import io
import json
import os
import re
import time
import urllib.request
import zipfile
import streamlit as st
from sarvamai import SarvamAI

CHAT_MODEL = "sarvam-105b"

VALID_BULBUL_V2_SPEAKERS = {
    "anushka", "manisha", "vidya", "arya", "abhilash", "karun", "hitesh"
}


def get_client() -> SarvamAI:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    api_key = os.getenv("SARVAM_API_KEY") or st.secrets.get("SARVAM_API_KEY", "")
    if not api_key:
        st.error("⚠️ SARVAM_API_KEY is missing! Add it to .env or .streamlit/secrets.toml.")
    return SarvamAI(api_subscription_key=str(api_key).strip())


def _doc_ai_parse_to_markdown(
    client: SarvamAI,
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    language: str = "en-IN",
    poll_interval: float = 1.5,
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


def _parse_structured_exam_text(raw_text: str) -> list[dict]:
    """Dynamically extracts numbered MCQs and detects whatever PART/SECTION headings exist in any PDF."""
    current_section = "General"
    cleaned_entries = []

    heading_re = re.compile(
        r"^(?:PART|SECTION|UNIT|MODULE|CHAPTER)\s+[A-Z0-9IVX]+(?:\s*[:–-]\s*.+)?$",
        re.I,
    )

    for raw_ln in raw_text.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if re.match(r"^Page\s+\d+$", ln, re.I) or re.match(r"^Questions\s+\d+\s*[–-]\s*\d+$", ln, re.I):
            continue
        if heading_re.match(ln):
            current_section = ln
            continue
        cleaned_entries.append((current_section, ln))

    if not cleaned_entries:
        return []

    tagged_lines = [f"@@SEC:{sec}@@{txt}" for sec, txt in cleaned_entries]
    joined = "\n".join(tagged_lines)

    blocks = re.split(r"\n(?=(?:@@SEC:[^@]+@@)?(?:Q\.?\s*)?\(?\d{1,3}[\.\)]\s+)", joined)
    parsed_questions = []

    for blk in blocks:
        sec_matches = re.findall(r"@@SEC:([^@]+)@@", blk)
        sec_label = sec_matches[0].strip() if sec_matches else "General"
        clean_blk = re.sub(r"@@SEC:[^@]+@@", "", blk).strip()

        m_q = re.match(r"^(?:Q\.?\s*)?\(?(\d{1,3})[\.\)]\s+(.*)", clean_blk, flags=re.S)
        if not m_q:
            continue
        q_num = int(m_q.group(1))
        body = m_q.group(2).strip()

        # Match Answer line anywhere after options (supports Ans:, Answer:, Ans., Correct Answer:, (B), B), etc.)
        ans_match = re.search(
            r"(?:^|\n|\s+)(?:Correct\s+)?Ans(?:wer)?(?:\s*Key)?\s*[:\-\.\)]\s*(.+)$",
            body,
            flags=re.I | re.S,
        )
        ans_text = ans_match.group(1).strip().replace("\n", " ") if ans_match else ""
        body_no_ans = body[: ans_match.start()].strip() if ans_match else body

        # Split options whether on separate lines or inline (A) ... B) ... C) ... D) ...)
        opt_parts = re.split(r"(?:\n|\s+)(?=\(?[A-Da-d][\.\)]\s+)", body_no_ans)
        q_stem = opt_parts[0].replace("\n", " ").strip()
        options = [p.replace("\n", " ").strip() for p in opt_parts[1:5]]

        if len(options) >= 2:
            final_ans = ""
            ans_clean = ans_text.lower().strip()
            # Extract option letter if answer starts with (B), B), B., or is just "b"
            m_letter = re.match(r"^\(?([a-d])(?:[\.\)\s:\-]|$)", ans_clean)
            ans_letter = m_letter.group(1) if m_letter else ""
            ans_stripped = re.sub(r"^\(?[a-d][\.\)]\s*", "", ans_clean).strip()

            for opt in options:
                opt_clean = opt.lower().strip()
                opt_stripped = re.sub(r"^\(?[a-d][\.\)]\s*", "", opt_clean).strip()
                if ans_letter and re.match(rf"^\(?{ans_letter}[\.\)]", opt_clean):
                    final_ans = opt
                    break
                if ans_stripped and (ans_stripped == opt_stripped or ans_stripped in opt_stripped or opt_stripped in ans_stripped):
                    final_ans = opt
                    break

            if not final_ans:
                final_ans = ans_text if ans_text else options[0]
            prefix = f"[{sec_label} • Q{q_num}] " if sec_label != "General" else f"[Q{q_num}] "
            parsed_questions.append(
                {
                    "q_num": q_num,
                    "section": sec_label,
                    "question": f"{prefix}{q_stem}",
                    "options": options,
                    "answer": final_ans,
                    "hint": f"Section: {sec_label} (Question #{q_num}). Eliminate unlikely options carefully.",
                }
            )

    return parsed_questions


@st.cache_data(show_spinner=False)
def _cached_pdf_extract(pdf_hash: str, pdf_bytes: bytes, filename: str) -> list[dict]:
    """Reads all pages dynamically, parses structured MCQs instantly, or falls back to Sarvam Document AI + Sarvam-M."""
    client = get_client()
    extracted_text = ""

    # 1. Read ALL pages for digital exam PDFs
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(pdf_bytes))
        extracted_text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except Exception:
        pass

    # 2. Fast dynamic parser for structured MCQ banks
    if extracted_text:
        structured_qs = _parse_structured_exam_text(extracted_text)
        if len(structured_qs) >= 3:
            return structured_qs

    # 3. Scanned/Image PDF path -> Sarvam Document AI
    if len(extracted_text) < 100:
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

        try:
            extracted_text = _doc_ai_parse_to_markdown(
                client=client,
                file_bytes=trimmed_bytes,
                filename=filename,
                mime_type="application/pdf",
                language="en-IN",
                poll_interval=1.5,
            )
        except Exception:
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
        raise ValueError("Could not extract readable text from this PDF. Try a clearer or text-based PDF.")

    # 4. Sarvam-M fallback for unstructured PDFs
    prompt = (
        "Extract up to 30 multiple-choice questions from the text below. Skip titles and instructions. "
        "Return ONLY a valid JSON list of objects with exact keys:\n"
        "- 'question': the question stem\n"
        "- 'options': list of 4 option strings like ['A) ...', 'B) ...', 'C) ...', 'D) ...']\n"
        "- 'answer': the exact matching option string from 'options'\n"
        "- 'hint': a short 1-sentence clue\n\n"
        f"{extracted_text[:6500]}"
    )
    chat_res = client.chat.completions(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": "Output ONLY a raw JSON array. No markdown fences, no commentary."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        max_tokens=3000,
    )
    msg = chat_res.choices[0].message
    raw = (getattr(msg, "content", None) or "").strip()

    start = raw.find("[")
    end = raw.rfind("]") + 1
    if start != -1 and end > start:
        try:
            parsed = json.loads(raw[start:end])
            if isinstance(parsed, list) and parsed:
                for idx_q, item in enumerate(parsed, 1):
                    item.setdefault("q_num", idx_q)
                    item.setdefault("section", "General")
                return parsed
        except json.JSONDecodeError:
            pass

    raise ValueError("Could not detect numbered questions in this PDF. Please try another exam PDF.")


def parse_pdf_to_questions(pdf_bytes: bytes, filename: str) -> list[dict]:
    """Cached entry point for dynamic PDF MCQ extraction."""
    pdf_hash = hashlib.md5(pdf_bytes).hexdigest()
    return _cached_pdf_extract(pdf_hash, pdf_bytes, filename)
def transcribe_team_voice(
    audio_bytes: bytes,
    lang_code: str = "te-IN",
    model: str = "saaras:v3",
    mode: str = "transcribe",
    keyterms: list[str] | None = None,
) -> str:
    """Transcribes spoken audio using Sarvam Saaras with verified v3/v2 fallback."""
    client = get_client()
    last_err = None
    for candidate_model in dict.fromkeys((model, "saaras:v3", "saaras:v4")):
        try:
            kwargs = {
                "file": ("recording.wav", io.BytesIO(audio_bytes), "audio/wav"),
                "model": candidate_model,
                "language_code": lang_code,
            }
            if candidate_model == "saaras:v3":
                kwargs["mode"] = "codemix"
            if keyterms:
                kwargs["keyterms"] = keyterms[:50]
            response = client.speech_to_text.transcribe(**kwargs)
            txt = (getattr(response, "transcript", "") or "").strip()
            if txt:
                return txt
        except Exception as e:
            last_err = e
            continue

    if last_err:
        st.error(f"🎙️ Sarvam Saaras STT Error: {last_err}")
    else:
        st.warning("🎙️ Saaras heard silence—try speaking closer to the mic for 2–3 seconds.")
    return ""


def transcribe_dictate_structured(
    audio_bytes: bytes,
    lang_code: str = "hi-IN",
    output_rules: str = "",
) -> dict:
    """Uses Sarvam Dictate (or Saaras fallback) for long-form spoken answers."""
    client = get_client()
    try:
        kwargs = {
            "file": ("dictation.wav", io.BytesIO(audio_bytes), "audio/wav"),
            "language_code": lang_code,
        }
        if output_rules:
            kwargs["output_rules"] = output_rules
        response = client.dictate.transcribe(**kwargs)
        return {
            "transcript": getattr(response, "transcript", ""),
            "output_text": getattr(getattr(response, "output", None), "text", ""),
        }
    except Exception:
        txt = transcribe_team_voice(audio_bytes, lang_code=lang_code, model="saaras:v3")
        return {"transcript": txt, "output_text": txt}


def verify_spoken_answer(
    question: str,
    expected_answer: str,
    spoken_text: str,
    threshold: float = 0.70,
) -> tuple[bool, float]:
    """Verifies spoken answer using Sarvam Prism (~44ms) with Sarvam-M fallback."""
    if not spoken_text or not spoken_text.strip():
        return False, 0.0

    spoken_low = spoken_text.strip().lower()
    exp_low = expected_answer.strip().lower()
    exp_body = re.sub(r"^[a-d]\)\s*", "", exp_low).strip()
    opt_letter = exp_low[0] if re.match(r"^[a-d]\)", exp_low) else ""

    if exp_body and exp_body in spoken_low:
        return True, 0.99
    if opt_letter and re.search(rf"\b(?:option\s+)?{opt_letter}\b", spoken_low):
        return True, 0.95

    client = get_client()

    # Primary: Sarvam Prism (~44ms)
    try:
        response = client.decisions.create(
            model="sarvam-prism",
            state=(
                f"Question: {question}\n"
                f"Correct Answer: {expected_answer}\n"
                f"Student Spoken Answer (may be in English or an Indian language): {spoken_text}"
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
    except Exception:
        pass

    # Fallback: Sarvam-M semantic grading
    try:
        res = client.chat.completions(
            model=CHAT_MODEL,
            messages=[
                {"role": "system", "content": "Reply ONLY with YES or NO."},
                {
                    "role": "user",
                    "content": (
                        f"Question: {question}\nCorrect Answer: {expected_answer}\n"
                        f"Student Said: {spoken_text}\nIs the student's answer correct?"
                    ),
                },
            ],
            temperature=0.0,
            max_tokens=10,
        )
        ans = (getattr(res.choices[0].message, "content", None) or "").strip().upper()
        is_ok = ans.startswith("YES")
        return is_ok, (0.90 if is_ok else 0.15)
    except Exception as e:
        st.error(f"Grading Error: {e}")
        return False, 0.0


def generate_conversational_tutor_reply(
    messages: list[dict],
    model: str = "sarvam-105b-conversations",
) -> str:
    """Fast conversational AI Tutor turns after or between rounds."""
    client = get_client()
    res = client.chat.completions(model=model, messages=messages, max_tokens=600)
    msg = res.choices[0].message
    return getattr(msg, "content", None) or getattr(msg, "reasoning_content", None) or "Let's break this step by step!"

@st.cache_data(show_spinner=False)
def translate_with_model(
    text: str,
    target_language_code: str = "hi-IN",
    source_language_code: str = "en-IN",
    model: str = "mayura:v1",
    speaker_gender: str = "Female",
) -> str:
    """Supports formal Sarvam Translate (:v1) with automatic Mayura (:v1) fallback."""
    if not text or not text.strip():
        return ""

    model_map = {
        "sarvam-translate": "sarvam-translate:v1",
        "mayura": "mayura:v1",
    }
    primary = model_map.get(model, model)
    client = get_client()

    for candidate in dict.fromkeys((primary, "mayura:v1", "sarvam-translate:v1")):
        max_len = 950 if "mayura" in candidate else 1900
        try:
            res = client.text.translate(
                input=text[:max_len],
                source_language_code=source_language_code,
                target_language_code=target_language_code,
                speaker_gender=speaker_gender,
                model=candidate,
            )
            if getattr(res, "translated_text", ""):
                return res.translated_text
        except Exception:
            continue
    return text


def synthesize_speech_with_fallback(
    text: str,
    language_code: str = "hi-IN",
    speaker: str = "anushka",
    preferred_model: str = "bulbul:v2",
    fallback_model: str = "bulbul:v3",
):
    """Synthesizes TTS with verified Bulbul speaker names so audio plays reliably."""
    client = get_client()
    safe_speaker = speaker if speaker in VALID_BULBUL_V2_SPEAKERS else "anushka"
    try:
        return client.text_to_speech.convert(
            text=text[:480],
            language_code=language_code,
            model="bulbul:v2",
            speaker=safe_speaker,
        )
    except Exception:
        return client.text_to_speech.convert(
            text=text[:480],
            language_code=language_code,
            model="bulbul:v3",
            speaker="priya",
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
        poll_interval=1.5,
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
    """Transcribes via Saaras and routes common commands in 0ms locally (Sarvam-M fallback)."""
    transcript = transcribe_team_voice(audio_bytes, lang_code=lang_code, model="saaras:v3")
    clean = transcript.strip()
    if not clean:
        return {"action": "none", "value": "", "transcript": ""}

    low = clean.lower()

    if any(w in low for w in ("upload", "file", "pdf", "image", "అప్‌లోడ్", "అప్లోడ్", "పిడిఎఫ్", "ఫైల్", "अपलोड", "पीडीएफ")):
        return {"action": "open_upload", "value": "", "transcript": clean}
    if any(w in low for w in ("reset", "restart", "రీసెట్", "రీస్టార్ట్", "रीसेट")):
        return {"action": "reset_match", "value": "", "transcript": clean}
    if any(w in low for w in ("csv", "download", "report", "సిఎస్వి", "డౌన్‌లోడ్", "డౌన్లోడ్", "डाउनलोड")):
        return {"action": "download_csv", "value": "", "transcript": clean}
    if any(w in low for w in ("read", "aloud", "speak", "రీడ్", "చదువు", "पढ़ो")):
        return {"action": "read_aloud", "value": "", "transcript": clean}
    if any(w in low for w in ("next", "skip", "నెక్స్ట్", "తర్వాత", "अगला")):
        return {"action": "next_question", "value": "", "transcript": clean}

    lang_map = {
        "english": "English Only",
        "ఇంగ్లీష్": "English Only",
        "ఇంగ్లిష్": "English Only",
        "इंग्लिश": "English Only",
        "telugu": "English + Telugu (తెలుగు)",
        "తెలుగు": "English + Telugu (తెలుగు)",
        "तेलुगु": "English + Telugu (తెలుగు)",
        "hindi": "English + Hindi (हिन्दी)",
        "హిందీ": "English + Hindi (हिन्दी)",
        "హింది": "English + Hindi (हिन्दी)",
        "हिन्दी": "English + Hindi (हिन्दी)",
        "हिंदी": "English + Hindi (हिन्दी)",
        "tamil": "English + Tamil (தமிழ்)",
        "తమిళ్": "English + Tamil (தமிழ்)",
        "తమిళం": "English + Tamil (தமிழ்)",
        "தமிழ்": "English + Tamil (தமிழ்)",
        "kannada": "English + Kannada (ಕನ್ನಡ)",
        "కన్నడ": "English + Kannada (ಕನ್ನಡ)",
        "ಕನ್ನಡ": "English + Kannada (ಕನ್ನಡ)",
        "malayalam": "English + Malayalam (മലയാളം)",
        "మలయాళం": "English + Malayalam (മലയാളം)",
        "മലയാളം": "English + Malayalam (മലയാളം)",
        "marathi": "English + Marathi (मराठी)",
        "మరాఠీ": "English + Marathi (मराठी)",
        "मराठी": "English + Marathi (मराठी)",
        "bengali": "English + Bengali (বাংলা)",
        "బెంగాలీ": "English + Bengali (বাংলা)",
        "বাংলা": "English + Bengali (বাংলা)",
        "gujarati": "English + Gujarati (ગુજરાતી)",
        "గుజరాతీ": "English + Gujarati (ગુજરાતી)",
        "ગુજરાતી": "English + Gujarati (ગુજરાતી)",
        "punjabi": "English + Punjabi (ਪੰਜਾਬੀ)",
        "పంజాబీ": "English + Punjabi (ਪੰਜਾਬੀ)",
        "ਪੰਜਾਬੀ": "English + Punjabi (ਪੰਜਾਬੀ)",
        "odia": "English + Odia (ଓଡ଼ିଆ)",
        "ఒడియా": "English + Odia (ଓଡ଼ିଆ)",
        "ଓଡ଼ିଆ": "English + Odia (ଓଡ଼ିଆ)",
    }
    for kw, target_lbl in lang_map.items():
        if kw in low:
            return {"action": "set_language", "value": target_lbl, "transcript": clean}

    word_to_q = {
        "50": "50", "fifty": "50",
        "20": "20", "twenty": "20",
        "10": "10", "ten": "10",
        "7": "7", "seven": "7",
        "5": "5", "five": "5",
        "3": "3", "three": "3",
        "max": "Max", "maximum": "Max",
    }
    for word, q_val in word_to_q.items():
        if re.search(rf"\b{word}\b", low):
            return {"action": "set_questions", "value": q_val, "transcript": clean}

    client = get_client()
    prompt = (
        "Map the spoken arena command (which may be transliterated in Telugu/Hindi script) to ONE JSON object with keys 'action' and 'value'.\n"
        "Allowed actions: 'open_upload', 'set_language', 'set_questions', 'reset_match', "
        "'download_csv', 'next_question', 'read_aloud', 'answer_alpha', 'answer_omega', 'none'.\n"
        "For 'set_language', 'value' MUST be one of: 'English Only', 'English + Telugu (తెలుగు)', "
        "'English + Hindi (हिन्दी)', 'English + Tamil (தமிழ்)', 'English + Kannada (ಕನ್ನಡ)', "
        "'English + Malayalam (മലയാളം)', 'English + Marathi (मराठी)', 'English + Bengali (বাংলা)', "
        "'English + Gujarati (ગુજરાતી)', 'English + Punjabi (ਪੰਜਾਬੀ)', 'English + Odia (ଓଡ଼ିଆ)'.\n"
        f"Spoken command: {clean}"
    )
    res = client.chat.completions(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": "Output ONLY valid JSON with keys 'action' and 'value'."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.0,
        max_tokens=100,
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
        "transcript": clean,
    }
