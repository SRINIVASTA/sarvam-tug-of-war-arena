import os
import base64
import random
import pandas as pd
import streamlit as st
from src.sarvam_pro_services import (
    clone_teacher_voice,
    generate_conversational_tutor_reply,
    parse_arena_voice_command,
    parse_cropped_problem_vision_3b,
    parse_pdf_to_questions,
    submit_document_translation_job,
    synthesize_speech_with_fallback,
    transcribe_dictate_structured,
    transcribe_team_voice,
    translate_with_model,
    verify_spoken_answer,
)
from src.ui_components import render_arena_svg, render_footer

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

WIN_OPTIONS = (3, 5, 7, 10, 20, 50, "Max")


def _resolve_quota(total_questions: int, win_option: int | str) -> int:
    if win_option == "Max":
        return max(1, total_questions // 2) if total_questions > 1 else 1
    return int(win_option)


# 👇 PASTE _check_option_match RIGHT HERE 👇
def _check_option_match(chosen_text: str, expected_text: str, options: list[str]) -> bool:
    c = chosen_text.strip().lower().removeprefix("option").strip()
    e = expected_text.strip().lower().replace("answer:", "").strip()
    if not e or e == "verify with ai tutor":
        return False

    # If user spoke just a letter ("a", "b", "c", "d"), expand it to that option's full text
    if len(c) == 1 and c in {"a", "b", "c", "d"}:
        for opt in options:
            if opt.strip().lower().startswith((f"{c})", f"{c}.")):
                c = opt.strip().lower()
                break

    clean_c = c.split(")", 1)[-1].strip() if len(c) > 2 and c[1] in ").:" else c
    clean_e = e.split(")", 1)[-1].strip() if len(e) > 2 and e[1] in ").:" else e

    if clean_c == clean_e or (clean_e and clean_e in clean_c) or (clean_c and clean_c in clean_e):
        return True

    if len(clean_e) == 1 and clean_e in {"a", "b", "c", "d"}:
        return c.startswith((f"{clean_e})", f"{clean_e}.")) or c == clean_e

    return False


def _build_team_queues(questions: list[dict], win_option: int | str) -> tuple[list[dict], list[dict]]:
    """Builds independent, non-colliding randomized question lists avoiding previously played questions."""
    n = len(questions)
    quota = _resolve_quota(n, win_option)
    if n == 0:
        return [], []
    if n == 1:
        return [questions[0]] * quota, [questions[0]] * quota

    used = st.session_state.get("pro_used_q_keys", set())
    fresh_indices = [
        i for i, q in enumerate(questions)
        if (q.get("section", ""), q.get("q_num", i), q.get("question", "")[:40]) not in used
    ]

    # Reset used history only after all 200 questions have been played
    if len(fresh_indices) < quota * 2:
        st.session_state.pro_used_q_keys = set()
        fresh_indices = list(range(n))

    random.shuffle(fresh_indices)

    if len(fresh_indices) >= quota * 2:
        idx_a = fresh_indices[:quota]
        idx_b = fresh_indices[quota : quota * 2]
    else:
        idx_a = [fresh_indices[i % len(fresh_indices)] for i in range(quota)]
        rotated = fresh_indices[1:] + fresh_indices[:1]
        idx_b = [rotated[i % len(fresh_indices)] for i in range(quota)]

    newly_used = {
        (questions[i].get("section", ""), questions[i].get("q_num", i), questions[i].get("question", "")[:40])
        for i in (idx_a + idx_b)
    }
    st.session_state.pro_used_q_keys = st.session_state.get("pro_used_q_keys", set()) | newly_used

    return [questions[i] for i in idx_a], [questions[i] for i in idx_b]

def _init_pro_state() -> None:
    defaults = {
        "pro_all_questions": [],
        "pro_questions": [],
        "pro_queue_a": [],
        "pro_queue_b": [],
        "pro_used_q_keys": set(),
        "pro_match_id": 1,
        "pro_q_idx": 0,
        "pro_q_idx_a": 0,
        "pro_q_idx_b": 0,
        "pro_lang_label": "English + Telugu (తెలుగు)",
        "pro_win_threshold": 5,
        "pro_rope_offset": 0,
        "pro_score_a": 0,
        "pro_score_b": 0,
        "pro_tutor_chat": [],
        "pro_custom_voice_id": None,
        "pro_logs": [],
        "pro_show_uploader": True,
        "pro_show_csv_banner": False,
        "pro_auto_read_aloud": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

def _reset_pro_match(clear_logs: bool = False) -> None:
    st.session_state.pro_match_id = st.session_state.get("pro_match_id", 1) + 1
    st.session_state.pro_rope_offset = 0
    st.session_state.pro_score_a = 0
    st.session_state.pro_score_b = 0
    st.session_state.pro_q_idx = 0
    st.session_state.pro_q_idx_a = 0
    st.session_state.pro_q_idx_b = 0
    st.session_state.pro_tutor_chat = []

    pool = st.session_state.pro_questions or st.session_state.pro_all_questions
    qa, qb = _build_team_queues(pool, st.session_state.pro_win_threshold)
    st.session_state.pro_queue_a = qa
    st.session_state.pro_queue_b = qb
    if clear_logs:
        st.session_state.pro_logs = []

def _sync_pro_voice_params() -> None:
    """Executes queued voice actions from URL params or Python Sarvam Voice Commander."""
    qp = st.query_params
    cmd = (qp.get("pro_cmd") or qp.get("vc_action") or "").strip().lower()
    val = (qp.get("pro_val") or qp.get("vc_value") or "").strip().lower()
    if not cmd and not val:
        return

    for k in ("pro_cmd", "pro_val", "vc_action", "vc_value"):
        if k in qp:
            del qp[k]

    lang_keywords = {
        "english only": "English Only",
        "telugu": "English + Telugu (తెలుగు)",
        "hindi": "English + Hindi (हिन्दी)",
        "tamil": "English + Tamil (தமிழ்)",
        "kannada": "English + Kannada (ಕನ್ನಡ)",
        "malayalam": "English + Malayalam (മലയാളം)",
        "marathi": "English + Marathi (मराठी)",
        "bengali": "English + Bengali (বাংলা)",
        "gujarati": "English + Gujarati (ગુજરાતી)",
        "punjabi": "English + Punjabi (ਪੰਜਾਬੀ)",
        "odia": "English + Odia (ଓଡ଼ିଆ)",
    }
    if cmd == "lang" or any(k in val for k in lang_keywords):
        for k, label in lang_keywords.items():
            if k in val:
                st.session_state["_pending_pro_lang"] = label
                st.toast(f"🎙️ Language set to {label}", icon="🌐")
                st.rerun()

    if cmd == "win":
        for opt in WIN_OPTIONS:
            if str(opt).lower() in val:
                st.session_state["_pending_pro_win"] = opt
                _reset_pro_match(clear_logs=False)
                label = "Max questions" if opt == "Max" else f"{opt} questions/team"
                st.toast(f"🎙️ Match set to {label}", icon="🏆")
                st.rerun()

    if cmd == "reset":
        _reset_pro_match(clear_logs=True)
        st.toast("🎙️ Match Reset — New questions dealt!", icon="🔄")
        st.rerun()

    if cmd == "upload":
        st.session_state.pro_show_uploader = True
        st.toast("🎙️ Upload panel opened! Drop your PDF or Image below.", icon="📂")
        st.rerun()

    if cmd == "csv":
        st.session_state.pro_show_csv_banner = True
        st.toast("🎙️ CSV Telemetry ready at top of screen!", icon="📥")
        st.rerun()

    if cmd == "read":
        st.session_state.pro_auto_read_aloud = True
        st.rerun()

    if cmd == "next" and st.session_state.pro_questions:
        st.session_state.pro_q_idx += 1
        st.session_state.pro_q_idx_a += 1
        st.session_state.pro_q_idx_b += 1
        st.session_state.pro_tutor_chat = []
        st.rerun()

    if cmd in ("alpha", "omega") and st.session_state.pro_questions:
        is_alpha = cmd == "alpha"
        q_list = (
            (st.session_state.pro_queue_a if is_alpha else st.session_state.pro_queue_b)
            or st.session_state.pro_questions
        )
        raw_idx = st.session_state.pro_q_idx_a if is_alpha else st.session_state.pro_q_idx_b
        if raw_idx >= len(q_list):
            return
        current_q = q_list[raw_idx]
        options = current_q.get("options", [])
        pull_dir = -1 if is_alpha else 1
        team_label = "🔵 TEAM ALPHA" if is_alpha else "🟡 TEAM OMEGA"

        is_ok = _check_option_match(val, current_q.get("answer", ""), options)
        if is_ok:
            st.toast(f"✅ {team_label}: Correct!", icon="🔥")
            st.session_state.pro_rope_offset += pull_dir
            if is_alpha:
                st.session_state.pro_score_a += 1
            else:
                st.session_state.pro_score_b += 1
        else:
            st.toast(f"❌ {team_label}: Incorrect!", icon="⚠️")

        if is_alpha:
            st.session_state.pro_q_idx_a += 1
        else:
            st.session_state.pro_q_idx_b += 1
        st.session_state.pro_q_idx += 1
        st.session_state.pro_tutor_chat = []
        st.rerun()


def render_pro_mode() -> None:
    _init_pro_state()
    if "_pending_pro_lang" in st.session_state:
        st.session_state.pro_lang_label = st.session_state.pop("_pending_pro_lang")
    if "_pending_pro_win" in st.session_state:
        st.session_state.pro_win_threshold = st.session_state.pop("_pending_pro_win")
    _sync_pro_voice_params()

    # Hide floating Classic Mode Web Speech ("🎙️ Voice: OFF/ON") button in AI Pro Mode
    st.markdown(
        """
        <style>
        #sarvam-voice-btn, #voice-toggle-btn, .sarvam-voice-pill { display: none !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.components.v1.html(
        """
        <script>
        const doc = window.parent.document;
        doc.querySelectorAll('button, div').forEach(el => {
            if (el.innerText && el.innerText.trim().startsWith('🎙️ Voice:')) {
                el.style.display = 'none';
            }
        });
        </script>
        """,
        height=0,
    )

    match_id = st.session_state.pro_match_id

    if st.session_state.pro_show_csv_banner:
        if st.session_state.pro_logs:
            csv_bytes = pd.DataFrame(st.session_state.pro_logs).to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 Click Here to Save Pro Arena CSV Telemetry",
                data=csv_bytes,
                file_name="sarvam_pro_arena_telemetry.csv",
                mime="text/csv",
                use_container_width=True,
                key="pro_banner_csv_dl",
            )
        else:
            st.info("No match logs recorded yet—answer at least 1 question first to generate CSV logs.")
        st.session_state.pro_show_csv_banner = False

    st.markdown("## 🚀 Sarvam AI Pro Arena (PDF + Multimodal Voice Battle)")

    # --- TOP CONTROL BAR ---
    top_c1, top_c2, top_c3, top_c4, top_c5 = st.columns((1.8, 2.5, 2.0, 1.2, 1.5))

    with top_c1:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        total_loaded = len(st.session_state.pro_all_questions or st.session_state.pro_questions)
        up_btn_label = f"📂 Files ({total_loaded} Qs)" if total_loaded else "📂 Upload PDF / Img"
        if st.button(up_btn_label, key="pro_toggle_up", use_container_width=True):
            st.session_state.pro_show_uploader = not st.session_state.pro_show_uploader
            st.rerun()

    with top_c2:
        st.selectbox(
            "🌐 Language",
            options=list(INDIC_LANGUAGES.keys()),
            key="pro_lang_label",
        )

    with top_c3:
        st.selectbox(
            "🎯 Match Length",
            options=list(WIN_OPTIONS),
            format_func=lambda x: "Max Questions" if x == "Max" else f"{x} Questions / Team",
            key="pro_win_threshold",
            on_change=lambda: _reset_pro_match(clear_logs=False),
        )

    with top_c4:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("🔄 Reset", key="pro_top_reset", use_container_width=True):
            _reset_pro_match(clear_logs=True)
            st.rerun()


    with top_c5:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.session_state.pro_logs:
            csv_bytes = pd.DataFrame(st.session_state.pro_logs).to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 CSV Report",
                data=csv_bytes,
                file_name="sarvam_pro_arena_telemetry.csv",
                mime="text/csv",
                use_container_width=True,
                key="pro_top_csv_dl",
            )
        else:
            st.button("📥 CSV (0)", disabled=True, use_container_width=True, key="pro_csv_disabled")
    selected_lang_label = st.session_state.pro_lang_label
    lang_code, lang_name, default_speaker_id = INDIC_LANGUAGES[selected_lang_label]

    # --- PYTHON SARVAM VOICE COMMANDER (AUTO-RUNS ON STOP) ---
    cmd_audio = st.audio_input(
        f"🎙️ Sarvam Voice Commander ({lang_name} / English): Tap mic, speak ('Open upload', 'Switch to Hindi', '10 questions', 'Max questions', 'Next', 'Reset', or 'CSV'), then tap Stop",
        key="pro_python_voice_cmd",
    )

    if cmd_audio is not None:
        audio_sig = f"{cmd_audio.name}_{cmd_audio.size}"
        if st.session_state.get("last_vc_audio_sig") != audio_sig:
            st.session_state["last_vc_audio_sig"] = audio_sig
            cmd_audio.seek(0)
            audio_bytes = cmd_audio.read()

            with st.spinner("Transcribing & executing command via Sarvam Saaras..."):
                cmd_res = parse_arena_voice_command(audio_bytes, lang_code=lang_code)
                act = cmd_res.get("action", "none")
                val = cmd_res.get("value", "")
                heard = cmd_res.get("transcript", "")

                if not heard:
                    st.warning("🎙️ No speech detected—speak clearly after tapping the mic, then tap Stop.")
                else:
                    st.info(f"🎙️ **Heard:** _{heard}_ → **Action:** `{act}`")
                    heard_clean = f" {heard.lower().strip('.!?,')} "
                    word_nums = {
                        "three": 3, "3": 3,
                        "five": 5, "5": 5,
                        "seven": 7, "7": 7,
                        "ten": 10, "10": 10,
                        "twenty": 20, "20": 20,
                        "fifty": 50, "50": 50,
                        "max": "Max", "maximum": "Max", "all": "Max",
                    }
                    detected_win = next(
                        (num for word, num in word_nums.items() if f" {word} " in heard_clean),
                        None,
                    )

                    if act == "open_upload":
                        st.session_state.pro_show_uploader = True
                        st.rerun()
                    elif act == "set_language" and val in INDIC_LANGUAGES:
                        st.session_state["_pending_pro_lang"] = val
                        st.rerun()
                    elif act == "set_questions" or detected_win is not None:
                        parsed_win = (
                            detected_win
                            if detected_win is not None
                            else ("Max" if "max" in val.lower() else (int(val) if val.isdigit() else None))
                        )
                        if parsed_win in WIN_OPTIONS:
                            st.session_state["_pending_pro_win"] = parsed_win
                            _reset_pro_match(clear_logs=False)
                            st.rerun()
                    elif act == "reset_match":
                        _reset_pro_match(clear_logs=True)
                        st.rerun()
                    elif act == "download_csv":
                        st.session_state.pro_show_csv_banner = True
                        st.rerun()
                    elif act == "read_aloud":
                        st.session_state.pro_auto_read_aloud = True
                        st.rerun()
                    elif act == "next_question" and st.session_state.pro_questions:
                        st.session_state.pro_q_idx += 1
                        st.session_state.pro_q_idx_a += 1
                        st.session_state.pro_q_idx_b += 1
                        st.session_state.pro_tutor_chat = []
                        st.rerun()
                    elif act in ("answer_alpha", "answer_omega") and st.session_state.pro_questions:
                        st.query_params["pro_cmd"] = "alpha" if act == "answer_alpha" else "omega"
                        st.query_params["pro_val"] = val
                        st.rerun()
                    elif any(g in heard.lower() for g in ("hello", "hi", "namaste", "నమస్కారం", "नमस्ते")):
                        st.toast("👋 Welcome to Sarvam AI Pro Arena! Try 'Switch to Telugu' or '10 questions'.", icon="🪢")
                    else:
                        st.warning(f"Heard '{heard}', but didn't match a command. Try 'Open upload', 'Switch to Telugu', or 'Next question'.")

    # --- SIDEBAR: 7 ENGINE SETTINGS & OPTIONAL TOOLS ---
    with st.sidebar:
        with st.expander("⚙️ Engine Settings (11-Model Controls)", expanded=True):
            stt_model = st.radio("1. STT Engine (Saaras)", ["saaras:v3", "saaras:v4"], index=0, key="pro_stt_radio")
            tts_model = st.radio("2. TTS Engine (Bulbul)", ["bulbul:v3", "bulbul:v4-flash"], index=0, key="pro_tts_radio")
            trans_model = st.radio(
                "3. Translation Style",
                ["sarvam-translate", "mayura"],
                format_func=lambda x: "Sarvam Translate (Formal)" if x == "sarvam-translate" else "Mayura (Colloquial)",
                key="pro_trans_radio",
            )
            use_dictate = st.checkbox("4. Use Sarvam Dictate (Long Answers)", value=False, key="pro_dictate_chk")

            tutor_model = st.radio(
                "7. AI Tutor Model (Token Factory)",
                ["sarvam-105b-conversations", "sarvam-105b", "gemma-4-31b-it"],
                index=0,
                key="pro_tutor_radio",
            )

            st.divider()
            st.caption("5. Instant Voice Cloning (Beta)")
            clone_audio = st.audio_input("Record 5s Teacher Voice Sample", key="clone_sample")
            if clone_audio and st.button("Clone Teacher Voice", key="pro_clone_btn"):
                try:
                    res = clone_teacher_voice(clone_audio.getvalue())
                    st.session_state.pro_custom_voice_id = getattr(res, "voice_id", None)
                    st.success("Teacher voice cloned!")
                except Exception as e:
                    st.warning(f"Voice cloning unavailable: {e}")

            st.divider()
            st.caption("6. Full PDF Layout Translation")
            doc_trans_pdf = st.file_uploader("Translate Entire PDF", type=["pdf"], key="doc_trans_up")
            if doc_trans_pdf and st.button("Start PDF Translation Job", key="pro_doctrans_btn"):
                try:
                    target_list = ["hi-IN"] if lang_code == "en-IN" else [lang_code]
                    job = submit_document_translation_job(
                        doc_trans_pdf.getvalue(), doc_trans_pdf.name, target_list
                    )
                    st.success(f"Translation job queued: {getattr(job, 'job_id', 'Started')}")
                except Exception as e:
                    st.warning(f"Document translation unavailable: {e}")

    # --- STEP 1: DYNAMIC EXAM PDF & IMAGE UPLOADERS ---
    if st.session_state.pro_show_uploader or not st.session_state.pro_questions:
        with st.container(border=True):
            st.markdown("#### 📂 Step 1: Upload Exam PDF (NCC / NSS / STEM) or Problem Image")
            col_up1, col_up2 = st.columns([1.4, 1])

            with col_up1:
                sample_pdf_path = "assets/NSS,NCC 200 MCQS.pdf"
                if os.path.exists(sample_pdf_path):
                    with open(sample_pdf_path, "rb") as f:
                        sample_pdf_bytes = f.read()
                    st.download_button(
                        "📥 Download Sample Exam PDF (NCC & NSS 200 MCQS)",
                        data=sample_pdf_bytes,
                        file_name="NSS_NCC_200_MCQS.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        key="pro_dl_sample_pdf_btn",
                    )

                pdf_file = st.file_uploader(
                    "📄 Select Exam PDF from Downloads (Sarvam Vision 2.1 + 105B)",
                    type=["pdf"],
                    key="pro_pdf_up",
                )
                if pdf_file is not None:
                    pdf_bytes = pdf_file.getvalue()
                    if st.button(
                        f"⚡ Generate Exam Battle from '{pdf_file.name}'",
                        key="pro_gen_pdf_btn",
                        type="primary",
                        use_container_width=True,
                    ):
                        with st.spinner(f"Parsing '{pdf_file.name}' dynamically..."):
                            try:
                                questions = parse_pdf_to_questions(pdf_bytes, pdf_file.name)
                                if questions:
                                    st.session_state.pro_all_questions = questions
                                    st.session_state.pro_questions = questions
                                    st.session_state.pro_show_uploader = False
                                    _reset_pro_match(clear_logs=False)
                                    st.toast(f"✅ Loaded {len(questions)} questions from {pdf_file.name}!", icon="🔥")
                                    st.rerun()
                                else:
                                    st.warning("No questions could be extracted from this PDF.")
                            except Exception as e:
                                st.error(f"PDF Processing Error: {e}")

            with col_up2:
                img_file = st.file_uploader(
                    "📸 Or Snap Single Question Image (Sarvam Vision 3B)",
                    type=["png", "jpg", "jpeg"],
                    key="pro_img_up",
                )
                if img_file is not None:
                    img_bytes = img_file.getvalue()
                    if st.button("⚡ Extract Image Problem", key="pro_gen_img_btn", use_container_width=True):
                        with st.spinner("Scanning problem with Sarvam Vision 3B..."):
                            try:
                                extracted = parse_cropped_problem_vision_3b(img_bytes, img_file.name).strip()
                                if extracted:
                                    new_q = {
                                        "q_num": 1,
                                        "section": "General",
                                        "question": extracted[:400],
                                        "options": [],
                                        "answer": "Verify with AI Tutor",
                                        "hint": "Break down the given values step by step.",
                                    }
                                    st.session_state.pro_all_questions.insert(0, new_q)
                                    st.session_state.pro_questions.insert(0, new_q)
                                    _reset_pro_match(clear_logs=False)
                                    st.session_state.pro_show_uploader = False
                                    st.rerun()
                                else:
                                    st.warning("No readable text found in the image. Try a clearer photo.")
                            except Exception as e:
                                st.error(f"Image Processing Error: {e}")
    win_thresh = st.session_state.pro_win_threshold

    if not st.session_state.pro_questions:
        render_arena_svg(rope_pos=0, win_threshold=5)
        st.info("Upload an exam PDF or problem screenshot above to start a Pro Voice Battle.")
        render_footer()
        return

    # --- DYNAMIC PDF SECTION SWITCHER ---
    all_qs = st.session_state.pro_all_questions or st.session_state.pro_questions
    dynamic_sections = list(
        dict.fromkeys(q["section"] for q in all_qs if q.get("section") and q["section"] != "General")
    )

    if len(dynamic_sections) > 1:
        all_label = f"All Sections ({len(all_qs)} Qs)"
        sec_options = [all_label] + dynamic_sections
        selected_sec = st.radio(
            "📑 Detected PDF Sections",
            options=sec_options,
            horizontal=True,
            key="pro_dynamic_section_radio",
        )
        target_qs = (
            all_qs
            if selected_sec == all_label
            else [q for q in all_qs if q.get("section") == selected_sec]
        )
        if target_qs and target_qs != st.session_state.pro_questions:
            st.session_state.pro_questions = target_qs
            _reset_pro_match(clear_logs=False)
            st.rerun()

    # --- BUILD/ENSURE INDEPENDENT TEAM QUEUES ---
    expected_quota = _resolve_quota(len(st.session_state.pro_questions), win_thresh)
    if (
        not st.session_state.pro_queue_a
        or not st.session_state.pro_queue_b
        or len(st.session_state.pro_queue_a) != expected_quota
    ):
        qa, qb = _build_team_queues(st.session_state.pro_questions, win_thresh)
        st.session_state.pro_queue_a = qa
        st.session_state.pro_queue_b = qb
        st.session_state.pro_q_idx_a = 0
        st.session_state.pro_q_idx_b = 0

    quota = len(st.session_state.pro_queue_a)
    idx_a = st.session_state.pro_q_idx_a
    idx_b = st.session_state.pro_q_idx_b

    # --- 3D HTML5 CANVAS STADIUM RENDERER ---
    render_arena_svg(
        rope_pos=st.session_state.pro_rope_offset,
        win_threshold=quota,
        team_a_name=f"TEAM ALPHA ({st.session_state.pro_score_a}/{quota})",
        team_b_name=f"TEAM OMEGA ({st.session_state.pro_score_b}/{quota})",
    )

    # --- CHECK MATCH COMPLETION ---
    if idx_a >= quota and idx_b >= quota:
        sa, sb = st.session_state.pro_score_a, st.session_state.pro_score_b
        if sa > sb:
            st.success(f"🏆 **TEAM ALPHA WINS!** Final Score: {sa} – {sb}")
        elif sb > sa:
            st.success(f"🏆 **TEAM OMEGA WINS!** Final Score: {sb} – {sa}")
        else:
            st.info(f"🤝 **IT'S A TIE!** Final Score: {sa} – {sb}")
        if st.button("🔄 Play Again", type="primary", use_container_width=True):
            _reset_pro_match(clear_logs=False)
            st.rerun()
        render_footer()
        return

    # --- SPLIT-SCREEN INDEPENDENT TEAM CARDS + TAP + AUTO-SUBMIT VOICE BUZZERS ---
    st.divider()
    team_a_col, team_b_col = st.columns(2)

    teams_config = [
        ("🔵 TEAM ALPHA", "team_a", team_a_col, -1, st.session_state.pro_queue_a, idx_a, "pro_q_idx_a"),
        ("🟡 TEAM OMEGA", "team_b", team_b_col, 1, st.session_state.pro_queue_b, idx_b, "pro_q_idx_b"),
    ]

    active_tutor_q = None

    for team_label, team_key, col, pull_dir, t_queue, t_idx, idx_state_key in teams_config:
        with col:
            st.markdown(f"#### {team_label}")
            if t_idx >= quota:
                st.success(f"✅ {team_label} finished all {quota} questions! Waiting for opponent...")
                continue

            current_q = t_queue[t_idx]
            if active_tutor_q is None:
                active_tutor_q = current_q
            options = current_q.get("options", [])

            full_q_text = current_q["question"]
            if options:
                full_q_text += "\n" + "  |  ".join(options)

            if lang_code == "en-IN":
                translated_q = ""
                translated_block = ""
            else:
                translated_q = translate_with_model(
                    full_q_text,
                    target_language_code=lang_code,
                    model=trans_model,
                )
                translated_block = f'<div style="font-size:0.85em;color:#fbbf24;margin-top:8px;">{translated_q}</div>'

            options_html = ""
            if options:
                opts_formatted = "<br>".join(f"&nbsp;&nbsp;• <b>{opt}</b>" for opt in options)
                options_html = f'<div style="text-align:left;margin-top:8px;font-size:0.95em;color:#e2e8f0;">{opts_formatted}</div>'

            st.markdown(
                f"""
                <div class="question-box">
                    <div style="font-size:0.85rem;color:#38bdf8;margin-bottom:4px;">{team_label} • QUESTION {t_idx + 1} / {quota}</div>
                    <div>{current_q['question']}</div>
                    {options_html}
                    {translated_block}
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Per-team Read Aloud & Skip buttons
            b_col1, b_col2 = st.columns(2)
            with b_col1:
                if st.button(f"🔊 Read ({lang_name})", key=f"read_{team_key}_q{t_idx}", use_container_width=True):
                    speaker = st.session_state.pro_custom_voice_id or default_speaker_id
                    tts_text = full_q_text if lang_code == "en-IN" else translated_q
                    tts_res = synthesize_speech_with_fallback(
                        text=tts_text,
                        language_code=lang_code,
                        speaker=speaker,
                        preferred_model=tts_model,
                    )
                    audios = getattr(tts_res, "audios", None)
                    if audios:
                        st.audio(base64.b64decode(audios[0]), format="audio/wav", autoplay=True)
            with b_col2:
                if st.button("⏭️ Skip Question", key=f"skip_{team_key}_q{t_idx}", use_container_width=True):
                    st.session_state[idx_state_key] += 1
                    st.rerun()

            # Tap Option Buttons (Advances this team's question on answer)
            if options:
                opt_cols = st.columns(2)
                for o_i, opt_text in enumerate(options):
                   if opt_cols[o_i % 2].button(opt_text, key=f"tap_{team_key}_m{match_id}_q{t_idx}_{o_i}", use_container_width=True):
                        is_tap_ok = _check_option_match(opt_text, current_q.get("answer", ""), options)
                        st.session_state.pro_logs.append(
                            {
                                "Team": team_label,
                                "Question_No": t_idx + 1,
                                "Language": selected_lang_label,
                                "Match_Target": quota,
                                "Question": current_q["question"],
                                "Input_Mode": "Tap Option",
                                "Spoken_Or_Selected": opt_text,
                                "Correct_Answer": current_q["answer"],
                                "Is_Correct": is_tap_ok,
                                "Prism_Confidence": 1.0 if is_tap_ok else 0.0,
                            }
                        )
                        if is_tap_ok:
                            st.toast(f"✅ {team_label}: Correct!", icon="🔥")
                            st.session_state.pro_rope_offset += pull_dir
                            if pull_dir < 0:
                                st.session_state.pro_score_a += 1
                            else:
                                st.session_state.pro_score_b += 1
                        else:
                            st.toast(f"❌ {team_label}: Incorrect!", icon="⚠️")

                        st.session_state[idx_state_key] += 1
                        st.session_state.pro_tutor_chat = []
                        st.rerun()


            # Voice Buzzer (Advances this team's question on answer)
            audio_val = st.audio_input(f"🎙️ Speak answer ({lang_name}) — auto-grades on Stop", key=f"{team_key}_m{match_id}_q{t_idx}")
            if audio_val is not None:
                team_sig = f"{team_key}_m{match_id}_q{t_idx}_{audio_val.name}_{audio_val.size}"
                if st.session_state.get(f"last_sig_{team_key}") != team_sig:
                    st.session_state[f"last_sig_{team_key}"] = team_sig
                    audio_val.seek(0)
                    raw_bytes = audio_val.read()

                    if use_dictate:
                        dict_res = transcribe_dictate_structured(raw_bytes, lang_code=lang_code)
                        transcript = dict_res["transcript"]
                    else:
                        transcript = transcribe_team_voice(raw_bytes, lang_code=lang_code, model=stt_model)

                    st.write(f"**Heard:** _{transcript}_")

                    is_correct, conf = verify_spoken_answer(
                        question=current_q["question"],
                        expected_answer=current_q["answer"],
                        spoken_text=transcript,
                    )
                    if not is_correct:
                        cleaned_spoken = transcript.strip().lower().removeprefix("option").strip()
                        if _check_option_match(cleaned_spoken, current_q.get("answer", ""), options):
                            is_correct = True
                            conf = max(conf, 0.95)

                    st.session_state.pro_logs.append(
                        {
                            "Team": team_label,
                            "Question_No": t_idx + 1,
                            "Language": selected_lang_label,
                            "Match_Target": quota,
                            "Question": current_q["question"],
                            "Input_Mode": "Voice (Saaras + Prism)",
                            "Spoken_Or_Selected": transcript,
                            "Correct_Answer": current_q["answer"],
                            "Is_Correct": is_correct,
                            "Prism_Confidence": round(conf, 3),
                        }
                    )
                    if is_correct:
                        st.toast(f"✅ {team_label}: Correct! ({conf:.0%})", icon="🔥")
                        st.session_state.pro_rope_offset += pull_dir
                        if pull_dir < 0:
                            st.session_state.pro_score_a += 1
                        else:
                            st.session_state.pro_score_b += 1
                    else:
                        st.toast(f"❌ {team_label}: Incorrect!", icon="⚠️")

                    st.session_state[idx_state_key] += 1
                    st.session_state.pro_tutor_chat = []
                    st.rerun()

    # --- CONVERSATIONAL AI TUTOR DRAWER ---
    st.divider()
    tutor_q = active_tutor_q or st.session_state.pro_questions[0]
    with st.expander("💡 Bilingual AI Tutor Chat (Sarvam 105B Conversations)", expanded=False):
        st.caption(f"Quick Hint: {tutor_q.get('hint', '')}")
        for msg in st.session_state.pro_tutor_chat:
            if msg["role"] != "system":
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])

        user_doubt = st.chat_input("Ask a follow-up doubt in English or your selected language...", key="pro_tutor_input")
        if user_doubt:
            if not st.session_state.pro_tutor_chat:
                st.session_state.pro_tutor_chat.append(
                    {
                        "role": "system",
                        "content": (
                            f"You are a friendly Indian STEM tutor. Explain step-by-step in simple "
                            f"{lang_name} + English code-mixed style. "
                            f"Current Question: {tutor_q['question']} | Answer: {tutor_q['answer']}"
                        ),
                    }
                )
            st.session_state.pro_tutor_chat.append({"role": "user", "content": user_doubt})
            reply = generate_conversational_tutor_reply(
                st.session_state.pro_tutor_chat,
                model=tutor_model,
            )
            st.session_state.pro_tutor_chat.append({"role": "assistant", "content": reply})
            st.rerun()

    render_footer()
