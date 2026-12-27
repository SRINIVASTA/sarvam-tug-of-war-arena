import base64
import pandas as pd
import streamlit as st
from src.sarvam_pro_services import (
    clone_teacher_voice,
    generate_conversational_tutor_reply,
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

LANG_OPTIONS = {
    "Telugu (తెలుగు)": "te-IN",
    "Hindi (हिन्दी)": "hi-IN",
    "Tamil (தமிழ்)": "ta-IN",
    "Kannada (ಕನ್ನಡ)": "kn-IN",
    "Malayalam (മലയാളം)": "ml-IN",
    "Marathi (मराठी)": "mr-IN",
    "Bengali (বাংলা)": "bn-IN",
    "Gujarati (ગુજરાતી)": "gu-IN",
    "Punjabi (ਪੰਜਾਬੀ)": "pa-IN",
    "Odia (ଓଡ଼ିଆ)": "or-IN",
}


def _init_pro_state() -> None:
    defaults = {
        "pro_questions": [],
        "pro_q_idx": 0,
        "pro_rope_offset": 0,  # Negative = Team Alpha pulls left, Positive = Team Omega pulls right
        "pro_score_a": 0,
        "pro_score_b": 0,
        "pro_tutor_chat": [],
        "pro_custom_voice_id": None,
        "pro_logs": [],
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def render_pro_mode() -> None:
    _init_pro_state()

    st.markdown("## 🚀 Sarvam AI Pro Arena (PDF + Multimodal Voice Battle)")

    # --- TOP CONTROL BAR (MATCHING CLASSIC MODE: LANGUAGE, QUESTIONS, RESET, CSV) ---
    top_c1, top_c2, top_c3, top_c4 = st.columns([2, 2, 1, 1])

    with top_c1:
        selected_lang_label = st.selectbox(
            "🌐 Language",
            list(LANG_OPTIONS.keys()),
            key="pro_lang_select",
        )
        lang_code = LANG_OPTIONS[selected_lang_label]

    with top_c2:
        total_loaded = len(st.session_state.pro_questions)
        if total_loaded > 0:
            q_labels = [
                f"Q{i+1}: {q['question'][:32]}..."
                for i, q in enumerate(st.session_state.pro_questions)
            ]
            chosen_idx = st.selectbox(
                "📋 Jump to Question",
                range(total_loaded),
                index=st.session_state.pro_q_idx % total_loaded,
                format_func=lambda i: q_labels[i],
                key="pro_q_jump",
            )
            if chosen_idx != (st.session_state.pro_q_idx % total_loaded):
                st.session_state.pro_q_idx = chosen_idx
                st.session_state.pro_tutor_chat = []
                st.rerun()
        else:
            st.selectbox("📋 Questions", ["Upload PDF / Image below"], disabled=True, key="pro_q_empty")

    with top_c3:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("🔄 Reset Match", key="pro_top_reset", use_container_width=True):
            st.session_state.pro_rope_offset = 0
            st.session_state.pro_score_a = 0
            st.session_state.pro_score_b = 0
            st.session_state.pro_q_idx = 0
            st.session_state.pro_logs = []
            st.rerun()

    with top_c4:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.session_state.pro_logs:
            csv_bytes = pd.DataFrame(st.session_state.pro_logs).to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 CSV Logs",
                data=csv_bytes,
                file_name="sarvam_pro_arena_telemetry.csv",
                mime="text/csv",
                use_container_width=True,
            )
        else:
            st.button("📥 CSV Logs", disabled=True, use_container_width=True, key="pro_csv_disabled")

    # --- SIDEBAR: 6 ENGINE SETTINGS & OPTIONAL TOOLS ---
    with st.sidebar:
        with st.expander("⚙️ Engine Settings (11-Model Controls)", expanded=True):
            stt_model = st.radio("1. STT Engine (Saaras)", ["saaras:v4", "saaras:v3"], index=0)
            tts_model = st.radio("2. TTS Engine (Bulbul)", ["bulbul:v4-flash", "bulbul:v3"], index=0)
            trans_model = st.radio(
                "3. Translation Style",
                ["sarvam-translate", "mayura"],
                format_func=lambda x: "Sarvam Translate (Formal)" if x == "sarvam-translate" else "Mayura (Colloquial)",
            )
            use_dictate = st.checkbox("4. Use Sarvam Dictate (Long Answers)", value=False)

            st.divider()
            st.caption("5. Instant Voice Cloning (Beta)")
            clone_audio = st.audio_input("Record 5s Teacher Voice Sample", key="clone_sample")
            if clone_audio and st.button("Clone Teacher Voice"):
                try:
                    res = clone_teacher_voice(clone_audio.getvalue())
                    st.session_state.pro_custom_voice_id = getattr(res, "voice_id", None)
                    st.success("Teacher voice cloned!")
                except Exception as e:
                    st.warning(f"Voice cloning unavailable: {e}")

            st.divider()
            st.caption("6. Full PDF Layout Translation")
            doc_trans_pdf = st.file_uploader("Translate Entire PDF", type=["pdf"], key="doc_trans_up")
            if doc_trans_pdf and st.button("Start PDF Translation Job"):
                try:
                    job = submit_document_translation_job(
                        doc_trans_pdf.getvalue(), doc_trans_pdf.name, [lang_code]
                    )
                    st.success(f"Translation job queued: {getattr(job, 'job_id', 'Started')}")
                except Exception as e:
                    st.warning(f"Document translation unavailable: {e}")

    # --- FEATURE 1 & 2: COLLAPSIBLE EXAM & IMAGE UPLOADERS ---
    has_questions = len(st.session_state.pro_questions) > 0
    uploader_label = (
        f"📂 Loaded {len(st.session_state.pro_questions)} Battle Questions (Click to Upload New PDF / Image)"
        if has_questions
        else "📂 Step 1: Upload Exam PDF or Problem Screenshot to Start"
    )

    with st.expander(uploader_label, expanded=not has_questions):
        col_up1, col_up2 = st.columns(2)
        with col_up1:
            pdf_file = st.file_uploader("📄 Upload Exam PDF (Sarvam Vision 2.1 + 105B)", type=["pdf"])
            if pdf_file and st.button("⚡ Generate Battle from PDF", use_container_width=True):
                try:
                    questions = parse_pdf_to_questions(pdf_file.getvalue(), pdf_file.name)
                    if questions:
                        st.session_state.pro_questions = questions
                        st.session_state.pro_q_idx = 0
                        st.session_state.pro_rope_offset = 0
                        st.session_state.pro_score_a = 0
                        st.session_state.pro_score_b = 0
                        st.rerun()
                    else:
                        st.warning("No questions could be extracted from this PDF.")
                except Exception as e:
                    st.error(f"PDF Processing Error: {e}")

        with col_up2:
            img_file = st.file_uploader("📸 Snap Single Problem Image (Sarvam Vision 3B)", type=["png", "jpg", "jpeg"])
            if img_file and st.button("⚡ Extract Image Problem", use_container_width=True):
                with st.spinner("Scanning problem with Sarvam Vision 3B..."):
                    extracted = parse_cropped_problem_vision_3b(img_file.getvalue(), img_file.name).strip()
                    if extracted:
                        st.session_state.pro_questions.insert(
                            0,
                            {
                                "question": extracted[:400],
                                "options": [],
                                "answer": "Verify with AI Tutor",
                                "hint": "Break down the given values step by step.",
                            },
                        )
                        st.session_state.pro_q_idx = 0
                        st.rerun()
                    else:
                        st.warning("No readable text found in the image. Try a clearer photo.")

    if not st.session_state.pro_questions:
        render_arena_svg(rope_pos=0, win_threshold=5)
        st.info("Upload an exam PDF or problem screenshot above to start a Pro Voice Battle.")
        render_footer()
        return

    # --- 3D HTML5 CANVAS STADIUM RENDERER ---
    total_q = len(st.session_state.pro_questions)
    win_thresh = max(1, (total_q // 2) + 1)
    render_arena_svg(
        rope_pos=st.session_state.pro_rope_offset,
        win_threshold=win_thresh,
        team_a_name=f"TEAM ALPHA ({st.session_state.pro_score_a}/{total_q})",
        team_b_name=f"TEAM OMEGA ({st.session_state.pro_score_b}/{total_q})",
    )

    # --- ACTIVE BATTLE STAGE ---
    idx = st.session_state.pro_q_idx % total_q
    current_q = st.session_state.pro_questions[idx]
    options = current_q.get("options", [])

    full_q_text = current_q["question"]
    if options:
        full_q_text += "\n" + "  |  ".join(options)

    translated_q = translate_with_model(
        full_q_text,
        target_language_code=lang_code,
        model=trans_model,
    )

    options_html = ""
    if options:
        opts_formatted = "<br>".join(f"&nbsp;&nbsp;• <b>{opt}</b>" for opt in options)
        options_html = f'<div style="text-align:left;margin-top:8px;font-size:0.95em;color:#e2e8f0;">{opts_formatted}</div>'

    st.markdown(
        f"""
        <div class="question-box">
            <div style="font-size:0.85rem;color:#38bdf8;margin-bottom:4px;">ROUND {idx + 1} / {total_q}</div>
            <div>{current_q['question']}</div>
            {options_html}
            <div style="font-size:0.85em;color:#fbbf24;margin-top:8px;">{translated_q}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- FEATURE 3: READ ALOUD BUTTON (BULBUL V4 FLASH / V3) ---
    nav_col1, nav_col2 = st.columns([1, 1])
    with nav_col1:
        if st.button("🔊 Read Aloud (Bulbul)", use_container_width=True):
            speaker = st.session_state.pro_custom_voice_id or "simran_en_customer"
            tts_res = synthesize_speech_with_fallback(
                text=translated_q,
                language_code=lang_code,
                speaker=speaker,
                preferred_model=tts_model,
            )
            audios = getattr(tts_res, "audios", None)
            if audios:
                st.audio(base64.b64decode(audios[0]), format="audio/wav")

    with nav_col2:
        if st.button("⏭️ Next Question", use_container_width=True):
            st.session_state.pro_q_idx += 1
            st.session_state.pro_tutor_chat = []
            st.rerun()

    # --- FEATURE 4: SPLIT-SCREEN TEAM TAP + VOICE BUZZERS (SAARAS + SARVAM PRISM) ---
    st.divider()
    team_a_col, team_b_col = st.columns(2)

    for team_label, team_key, col, pull_dir in [
        ("🔵 TEAM ALPHA", "team_a", team_a_col, -1),
        ("🟡 TEAM OMEGA", "team_b", team_b_col, 1),
    ]:
        with col:
            st.markdown(f"#### {team_label}")
            if options:
                opt_cols = st.columns(2)
                for o_i, opt_text in enumerate(options):
                    if opt_cols[o_i % 2].button(opt_text, key=f"tap_{team_key}_q{idx}_{o_i}", use_container_width=True):
                        expected = current_q["answer"].strip().lower()
                        chosen = opt_text.strip().lower()
                        is_tap_ok = (chosen == expected) or (expected in chosen) or (chosen in expected)
                        st.session_state.pro_logs.append(
                            {
                                "Team": team_label,
                                "Question_No": idx + 1,
                                "Language": selected_lang_label,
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
                            st.session_state.pro_q_idx += 1
                            st.session_state.pro_tutor_chat = []
                            st.rerun()
                        else:
                            st.toast(f"❌ Wrong! Answer: {current_q['answer']}", icon="⚠️")

            audio_val = st.audio_input(f"Or speak answer ({selected_lang_label})", key=f"{team_key}_q{idx}")
            if audio_val and st.button(f"⚡ Submit {team_label} Voice", key=f"sub_{team_key}_q{idx}", use_container_width=True):
                raw_bytes = audio_val.getvalue()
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

                st.session_state.pro_logs.append(
                    {
                        "Team": team_label,
                        "Question_No": idx + 1,
                        "Language": selected_lang_label,
                        "Question": current_q["question"],
                        "Input_Mode": "Voice (Saaras + Prism)",
                        "Spoken_Or_Selected": transcript,
                        "Correct_Answer": current_q["answer"],
                        "Is_Correct": is_correct,
                        "Prism_Confidence": round(conf, 3),
                    }
                )

                if is_correct:
                    st.success(f"✅ Correct! Prism Confidence: {conf:.0%}")
                    st.session_state.pro_rope_offset += pull_dir
                    if pull_dir < 0:
                        st.session_state.pro_score_a += 1
                    else:
                        st.session_state.pro_score_b += 1
                    st.session_state.pro_q_idx += 1
                    st.session_state.pro_tutor_chat = []
                    st.rerun()
                else:
                    st.error(f"❌ Not quite (Prism Confidence: {conf:.0%}). Try again or ask the AI Tutor!")

    # --- FEATURE 5: CONVERSATIONAL AI TUTOR DRAWER (SARVAM 105B CONVERSATIONS) ---
    st.divider()
    with st.expander("💡 Bilingual AI Tutor Chat (Sarvam 105B Conversations)", expanded=False):
        st.caption(f"Quick Hint: {current_q.get('hint', '')}")
        for msg in st.session_state.pro_tutor_chat:
            if msg["role"] != "system":
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])

        user_doubt = st.chat_input("Ask a follow-up doubt in English or your selected language...")
        if user_doubt:
            if not st.session_state.pro_tutor_chat:
                st.session_state.pro_tutor_chat.append(
                    {
                        "role": "system",
                        "content": (
                            f"You are a friendly Indian STEM tutor. Explain step-by-step in simple "
                            f"{selected_lang_label} + English code-mixed style. "
                            f"Current Question: {current_q['question']} | Answer: {current_q['answer']}"
                        ),
                    }
                )
            st.session_state.pro_tutor_chat.append({"role": "user", "content": user_doubt})
            reply = generate_conversational_tutor_reply(st.session_state.pro_tutor_chat)
            st.session_state.pro_tutor_chat.append({"role": "assistant", "content": reply})
            st.rerun()

    render_footer()
