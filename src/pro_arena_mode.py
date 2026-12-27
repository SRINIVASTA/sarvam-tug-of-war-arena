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


def _init_pro_state():
    defaults = {
        "pro_questions": [],
        "pro_q_idx": 0,
        "pro_rope_offset": 0,  # Negative = Team A winning, Positive = Team B winning
        "pro_score_a": 0,
        "pro_score_b": 0,
        "pro_tutor_chat": [],
        "pro_custom_voice_id": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _render_tug_of_war_bar(offset: int):
    """Visual tug-of-war progress bar (connects to your 3D canvas offset)."""
    # Clamp offset between -5 and +5
    clamped = max(-5, min(5, offset))
    pct = int((clamped + 5) * 10)
    st.markdown(
        f"""
        <div style="background:#1e293b;border-radius:12px;padding:12px;margin:10px 0;border:1px solid #334155;">
            <div style="display:flex;justify-content:space-between;font-weight:700;margin-bottom:6px;">
                <span style="color:#38bdf8;">🔵 TEAM A ({st.session_state.pro_score_a})</span>
                <span style="color:#facc15;">🪢 ROPE OFFSET: {clamped:+d}</span>
                <span style="color:#f43f5e;">🔴 TEAM B ({st.session_state.pro_score_b})</span>
            </div>
            <div style="width:100%;height:18px;background:linear-gradient(90deg,#0284c7 0%,#334155 50%,#e11d48 100%);border-radius:9px;position:relative;">
                <div style="position:absolute;left:{pct}%;top:-4px;width:24px;height:26px;background:#facc15;border-radius:50%;transform:translateX(-50%);box-shadow:0 0 10px #facc15;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_pro_mode():
    _init_pro_state()

    st.markdown("## 🚀 Sarvam AI Pro Arena (PDF + Multimodal Voice Battle)")

    # --- SIDEBAR: 6 ENGINE SETTINGS & OPTIONAL TOOLS ---
    with st.sidebar:
        st.markdown("### 🌐 Arena Language")
        selected_lang_label = st.selectbox("Target Indian Language", list(LANG_OPTIONS.keys()))
        lang_code = LANG_OPTIONS[selected_lang_label]

        with st.expander("⚙️ Engine Settings (11-Model Controls)", expanded=False):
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

    # --- FEATURE 1 & 2: PDF EXAM UPLOADER (VISION 2.1) & FORMULA SNAP (VISION 3B) ---
    col_up1, col_up2 = st.columns(2)
    with col_up1:
        pdf_file = st.file_uploader("📄 Upload Exam PDF (Sarvam Vision 2.1 + 105B)", type=["pdf"])
        if pdf_file and st.button("Generate Battle from PDF", use_container_width=True):
            questions = parse_pdf_to_questions(pdf_file.getvalue(), pdf_file.name)
            if questions:
                st.session_state.pro_questions = questions
                st.session_state.pro_q_idx = 0
                st.session_state.pro_rope_offset = 0
                st.success(f"Loaded {len(questions)} battle questions!")

    with col_up2:
        img_file = st.file_uploader("📸 Snap Single Problem Image (Sarvam Vision 3B)", type=["png", "jpg", "jpeg"])
        if img_file and st.button("Extract Image Problem", use_container_width=True):
            with st.spinner("Scanning problem with Sarvam Vision 3B..."):
                ocr_res = parse_cropped_problem_vision_3b(img_file.getvalue(), img_file.name)
                extracted = getattr(ocr_res, "text", "") or str(ocr_res)
                st.session_state.pro_questions.insert(
                    0,
                    {
                        "question": extracted[:400],
                        "answer": "Verify with AI Tutor",
                        "hint": "Break down the given values step by step.",
                    },
                )
                st.session_state.pro_q_idx = 0
                st.success("Image problem added to top of queue!")

    if not st.session_state.pro_questions:
        st.info("Upload an exam PDF or problem screenshot above to start a Pro Voice Battle.")
        return

    # --- ACTIVE BATTLE STAGE ---
    idx = st.session_state.pro_q_idx % len(st.session_state.pro_questions)
    current_q = st.session_state.pro_questions[idx]

    _render_tug_of_war_bar(st.session_state.pro_rope_offset)

    # Bilingual Question Card
    translated_q = translate_with_model(
        current_q["question"],
        target_language_code=lang_code,
        model=trans_model,
    )

    st.markdown(f"### Round {idx + 1} / {len(st.session_state.pro_questions)}")
    st.info(f"**EN:** {current_q['question']}\n\n**{selected_lang_label}:** {translated_q}")

    # --- FEATURE 3: READ ALOUD BUTTON (BULBUL V4 FLASH / V3) ---
    nav_col1, nav_col2, nav_col3 = st.columns([1, 1, 1])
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
                import base64
                st.audio(base64.b64decode(audios[0]), format="audio/wav")

    with nav_col2:
        if st.button("⏭️ Next Question", use_container_width=True):
            st.session_state.pro_q_idx += 1
            st.session_state.pro_tutor_chat = []
            st.rerun()

    with nav_col3:
        if st.button("🔄 Reset Match", use_container_width=True):
            st.session_state.pro_rope_offset = 0
            st.session_state.pro_score_a = 0
            st.session_state.pro_score_b = 0
            st.rerun()

    # --- FEATURE 4: SPLIT-SCREEN TEAM VOICE BUZZERS (SAARAS + SARVAM PRISM) ---
    st.divider()
    team_a_col, team_b_col = st.columns(2)

    for team_label, team_key, col, pull_dir in [
        ("🔵 Team A Voice Buzzer", "team_a", team_a_col, -1),
        ("🔴 Team B Voice Buzzer", "team_b", team_b_col, 1),
    ]:
        with col:
            st.markdown(f"#### {team_label}")
            audio_val = st.audio_input(f"Speak answer ({selected_lang_label})", key=f"{team_key}_q{idx}")
            if audio_val and st.button(f"⚡ Submit {team_label}", key=f"sub_{team_key}_q{idx}", use_container_width=True):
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

                if is_correct:
                    st.success(f"✅ Correct! Prism Confidence: {conf:.0%}")
                    st.session_state.pro_rope_offset += pull_dir
                    if pull_dir < 0:
                        st.session_state.pro_score_a += 1
                    else:
                        st.session_state.pro_score_b += 1
                    st.session_state.pro_q_idx += 1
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
