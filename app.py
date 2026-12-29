import time
import pandas as pd
import streamlit as st
from src.engine import MathEngine, MathProblem
from src.multiplayer_rooms import create_room, generate_join_qr, get_room_store
from src.sarvam_services import (
    INDIC_LANGUAGES,
    get_ai_solution,
    speak_text_b64,
    translate_bilingual,
)
from src.ui_components import inject_kiosk_css, render_arena_svg, render_footer, render_header
from src.voice_control import inject_voice_control, sync_voice_params

APP_URL = "https://sarvam-tug-of-war-arena-xomwrmpdfaehkunvkyfizy.streamlit.app"

st.set_page_config(
    page_title="Sarvam Tug-of-War Maths & Engineering Arena",
    page_icon="🪢",
    layout="wide",
    initial_sidebar_state="collapsed",
)

inject_kiosk_css()

if not st.session_state.get("authenticated") and "room" not in st.query_params:
    st.markdown("### 🪢 Sarvam Tug-of-War Arena — Demo Login")
    with st.form("demo_login_form"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if st.form_submit_button("Enter Arena", type="primary"):
            expected_u = str(st.secrets["DEMO_USER"]).strip()
            expected_p = str(st.secrets["DEMO_PASS"]).strip()
            if u.strip() == expected_u and p.strip() == expected_p:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Invalid username or password.")
    st.stop()

STREAMS = (
    "Brain Training - Logical Reasoning & IQ Puzzles",
    "Class 1 (Add & Subtract ≤ 10)",
    "Class 2-5 (Operations & Mult/Div)",
    "Class 6-8 (Percentages & Algebra)",
    "Class 9-10 (Quadratics, Coord Geometry & Trig)",
    "Inter - MPC (Calculus, Matrices & Trig)",
    "Inter - BiPC (Genetics, pH & Bio-Calculations)",
    "Inter - MEC / CEC (Commerce, Economics & Stats)",
    "Entrance - EAPCET / JEE (Vectors, Limits & Complex)",
    "Competitive - GATE (Engg Math & Aptitude)",
    "B.Tech - CSE / IT (Discrete Math, Binary & Big-O)",
    "B.Tech - ECE / EEE (Circuits, Signals & Laplace)",
    "B.Tech - Mechanical (Thermo, Fluids & Mechanics)",
    "B.Tech - Civil (Structures, Concrete & Geotech)",
    "Competitive - RRB / SSC / Banking Aptitude",
    "Bilingual Word Problems (Real-Life Bharat Math)",
    "B.Tech - AI & Data Science (ML Math & Neural Nets)",
    "Vedic Maths & Speed Calculation Tricks",
)

WIN_OPTIONS = (3, 5, 7, 10, 20, 50)

SYNC_KEYS = (
    "stream",
    "lang_label",
    "win_threshold",
    "rope_pos",
    "team_a_score",
    "team_b_score",
    "q_count_a",
    "q_count_b",
    "prob_a",
    "prob_b",
)


def pull_room_into_session(room: dict) -> None:
    for key in SYNC_KEYS:
        st.session_state[key] = room[key]


def push_session_to_room(room: dict) -> None:
    for key in SYNC_KEYS:
        room[key] = st.session_state[key]


def generate_unique_problem(stream: str, seen_set: set, max_attempts: int = 200) -> MathProblem:
    """Generates a problem guaranteed not to repeat any question in seen_set."""
    prob = MathEngine.generate(stream)
    for _ in range(max_attempts):
        if prob.question not in seen_set:
            seen_set.add(prob.question)
            return prob
        prob = MathEngine.generate(stream)
    seen_set.add(prob.question)
    return prob
def init_session() -> None:
    if "stream" not in st.session_state:
        st.session_state.stream = STREAMS[0]
    if "lang_label" not in st.session_state:
        st.session_state.lang_label = "English + Telugu (తెలుగు)"
    if "win_threshold" not in st.session_state:
        st.session_state.win_threshold = 5
    if "rope_pos" not in st.session_state:
        st.session_state.rope_pos = 0
    if "team_a_score" not in st.session_state:
        st.session_state.team_a_score = 0
    if "team_b_score" not in st.session_state:
        st.session_state.team_b_score = 0
    if "q_count_a" not in st.session_state:
        st.session_state.q_count_a = 0
    if "q_count_b" not in st.session_state:
        st.session_state.q_count_b = 0
    if "seen_a" not in st.session_state:
        st.session_state.seen_a = set()
    if "seen_b" not in st.session_state:
        st.session_state.seen_b = set()
    if "celebrated" not in st.session_state:
        st.session_state.celebrated = False
    if "prob_a" not in st.session_state:
        st.session_state.prob_a = generate_unique_problem(
            st.session_state.stream, st.session_state.seen_a
        )
        st.session_state.start_a = time.time()
    if "prob_b" not in st.session_state:
        st.session_state.prob_b = generate_unique_problem(
            st.session_state.stream, st.session_state.seen_b
        )
        st.session_state.start_b = time.time()
    if "logs" not in st.session_state:
        st.session_state.logs = []


def reset_match(new_stream: str) -> None:
    if st.session_state.stream != new_stream:
        st.session_state.stream = new_stream
    st.session_state.rope_pos = 0
    st.session_state.team_a_score = 0
    st.session_state.team_b_score = 0
    st.session_state.q_count_a = 0
    st.session_state.q_count_b = 0
    st.session_state.seen_a = set()
    st.session_state.seen_b = set()
    st.session_state.celebrated = False
    st.session_state.prob_a = generate_unique_problem(
        new_stream, st.session_state.seen_a
    )
    st.session_state.prob_b = generate_unique_problem(
        new_stream, st.session_state.seen_b
    )
    st.session_state.start_a = time.time()
    st.session_state.start_b = time.time()

    active_room = st.query_params.get("room", "").upper()
    if active_room in get_room_store():
        push_session_to_room(get_room_store()[active_room])


def handle_answer(team: str, selected: str) -> None:
    now = time.time()
    max_q = st.session_state.win_threshold

    if team == "A":
        if st.session_state.q_count_a >= max_q:
            return
        prob = st.session_state.prob_a
        elapsed = round(now - st.session_state.start_a, 2)
        is_correct = selected == prob.answer
        st.session_state.q_count_a += 1
        if is_correct:
            st.session_state.rope_pos -= 1
            st.session_state.team_a_score += 1
        if st.session_state.q_count_a < max_q:
            st.session_state.prob_a = generate_unique_problem(
                st.session_state.stream, st.session_state.seen_a
            )
            st.session_state.start_a = now
    else:
        if st.session_state.q_count_b >= max_q:
            return
        prob = st.session_state.prob_b
        elapsed = round(now - st.session_state.start_b, 2)
        is_correct = selected == prob.answer
        st.session_state.q_count_b += 1
        if is_correct:
            st.session_state.rope_pos += 1
            st.session_state.team_b_score += 1
        if st.session_state.q_count_b < max_q:
            st.session_state.prob_b = generate_unique_problem(
                st.session_state.stream, st.session_state.seen_b
            )
            st.session_state.start_b = now

    if is_correct:
        st.toast(f"✅ Team {team}: Correct! (+1 Pull)", icon="🔥")
    else:
        st.toast(f"❌ Team {team}: Wrong! Correct: {prob.answer}", icon="⚠️")

    st.session_state.logs.append(
        {
            "Team": f"Team {team}",
            "Question_No": (
                st.session_state.q_count_a if team == "A" else st.session_state.q_count_b
            ),
            "Language": st.session_state.lang_label,
            "Stream": st.session_state.stream,
            "Topic": prob.topic,
            "Question": prob.question,
            "Selected": selected,
            "Correct_Answer": prob.answer,
            "Is_Correct": is_correct,
            "Response_Time_Sec": elapsed,
        }
    )

    active_room = st.query_params.get("room", "").upper()
    if active_room in get_room_store():
        push_session_to_room(get_room_store()[active_room])


init_session()
render_header()

rooms = get_room_store()
room_code = st.query_params.get("room", "").upper()
is_remote_room = room_code in rooms

arena_mode = st.radio(
    "🎮 Arena Mode",
    [
        "⚡ Classic Mode (18 Tracks)",
        "🚀 AI Pro Mode (11 Sarvam Models)",
        "📱 2-Phone QR Room (Remote Battle)",
    ],
    horizontal=True,
    label_visibility="collapsed",
    key="arena_mode_selector",
    index=2 if is_remote_room else 0,
)

if arena_mode == "🚀 AI Pro Mode (11 Sarvam Models)":
    from src.pro_arena_mode import render_pro_mode
    render_pro_mode()
    st.stop()

my_team = None

if arena_mode == "📱 2-Phone QR Room (Remote Battle)":
    if not is_remote_room:
        if st.button("🔗 Create QR Code Room (You = Team A)", type="primary"):
            new_code = create_room(
                st.session_state.stream,
                st.session_state.lang_label,
                st.session_state.win_threshold,
                st.session_state.prob_a,
                st.session_state.prob_b,
            )
            st.query_params["room"] = new_code
            st.rerun()
        st.stop()

    room = rooms[room_code]
    if "player_team" not in st.session_state:
        if not room["team_a_claimed"]:
            room["team_a_claimed"] = True
            st.session_state["player_team"] = "A"
        elif not room["team_b_claimed"]:
            room["team_b_claimed"] = True
            st.session_state["player_team"] = "B"
        else:
            st.session_state["player_team"] = "SPECTATOR"

    my_team = st.session_state["player_team"]
    pull_room_into_session(room)

    if my_team == "A" and not room["team_b_claimed"]:
        q1, q2 = st.columns([1, 3])
        with q1:
            st.image(generate_join_qr(APP_URL, room_code), width=160)
        with q2:
            st.info(
                f"📱 **Room `{room_code}` Active** — You are **Team A**. Scan this QR code on Phone 2 to join **Team B**!"
            )
            st.code(f"{APP_URL}/?room={room_code}")
    else:
        st.success(f"🟢 **Room `{room_code}` Live** — You are playing as **Team {my_team}**")
sync_voice_params(STREAMS, WIN_OPTIONS)
inject_voice_control()

lang_code, lang_name, speaker_id = INDIC_LANGUAGES[st.session_state.lang_label]

# --- TOP CONTROL BAR (5 Columns) ---
ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4, ctrl_col5 = st.columns((3.2, 2.2, 1.8, 1.3, 1.5))

with ctrl_col1:
    with st.popover(f"📚 {st.session_state.stream}", use_container_width=True):
        for s_item in STREAMS:
            if st.button(s_item, key=f"btn_stream_{s_item}", use_container_width=True):
                reset_match(s_item)
                st.rerun()

with ctrl_col2:
    with st.popover(f"🌐 {st.session_state.lang_label}", use_container_width=True):
        for lbl in INDIC_LANGUAGES:
            if st.button(lbl, key=f"btn_lang_{lbl}", use_container_width=True):
                st.session_state.lang_label = lbl
                if is_remote_room:
                    push_session_to_room(rooms[room_code])
                st.rerun()

with ctrl_col3:
    with st.popover(f"🎯 {st.session_state.win_threshold} Questions / Team", use_container_width=True):
        for w_item in WIN_OPTIONS:
            if st.button(f"{w_item} Questions / Team", key=f"btn_win_{w_item}", use_container_width=True):
                st.session_state.win_threshold = w_item
                reset_match(st.session_state.stream)
                st.rerun()

with ctrl_col4:
    if st.button("🔄 Reset", use_container_width=True):
        reset_match(st.session_state.stream)
        st.rerun()

with ctrl_col5:
    if st.session_state.logs:
        csv_data = pd.DataFrame(st.session_state.logs).to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 CSV Report",
            data=csv_data,
            file_name="sarvam_tug_of_war_telemetry.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.button("📥 CSV (0)", disabled=True, use_container_width=True)


def render_bilingual_card(team_tag: str, q_num: int, prob: MathProblem, max_q: int) -> None:
    sub = translate_bilingual(prob.question, lang_code)
    sub_html = (
        f'<div style="font-size:0.78em;color:#7dd3fc;margin-top:5px;font-weight:600;">{sub}</div>'
        if sub
        else ""
    )
    st.markdown(
        f'<div class="question-box">{team_tag} [Q {q_num}/{max_q}] {prob.question}{sub_html}</div>',
        unsafe_allow_html=True,
    )


def render_sarvam_tools(team_key: str, prob: MathProblem) -> None:
    t1, t2 = st.columns(2)
    with t1:
        if st.button("🔊 Read", key=f"tts_{team_key}", use_container_width=True):
            spoken = translate_bilingual(prob.question, lang_code) or prob.question
            audio_b64 = speak_text_b64(spoken, lang_code, speaker_id)
            if audio_b64:
                st.audio(f"data:audio/wav;base64,{audio_b64}", autoplay=True)
            else:
                st.caption("Add SARVAM_API_KEY in Secrets for Bulbul v4 voice.")
    with t2:
        if st.button("💡 AI Step", key=f"ai_{team_key}", use_container_width=True):
            st.info(get_ai_solution(prob.question, prob.answer, lang_name))


def render_team_panel(team: str, max_q: int) -> None:
    if team == "A":
        if st.session_state.q_count_a >= max_q:
            st.info(f"✅ **Team A finished all {max_q} questions!** Waiting for Team B...")
            return
        prob = st.session_state.prob_a
        q_num = st.session_state.q_count_a + 1
        tag = "🔵"
    else:
        if st.session_state.q_count_b >= max_q:
            st.info(f"✅ **Team B finished all {max_q} questions!** Waiting for Team A...")
            return
        prob = st.session_state.prob_b
        q_num = st.session_state.q_count_b + 1
        tag = "🟡"

    render_bilingual_card(tag, q_num, prob, max_q)

    r1c1, r1c2 = st.columns(2)
    with r1c1:
        if st.button(f"A) {prob.choices[0]}", key=f"{team.lower()}_opt_0", use_container_width=True):
            handle_answer(team, prob.choices[0])
            st.rerun()
    with r1c2:
        if st.button(f"B) {prob.choices[1]}", key=f"{team.lower()}_opt_1", use_container_width=True):
            handle_answer(team, prob.choices[1])
            st.rerun()

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        if st.button(f"C) {prob.choices[2]}", key=f"{team.lower()}_opt_2", use_container_width=True):
            handle_answer(team, prob.choices[2])
            st.rerun()
    with r2c2:
        if st.button(f"D) {prob.choices[3]}", key=f"{team.lower()}_opt_3", use_container_width=True):
            handle_answer(team, prob.choices[3])
            st.rerun()

    render_sarvam_tools(team, prob)


def render_battle_stage() -> None:
    if is_remote_room:
        pull_room_into_session(rooms[room_code])

    max_q = st.session_state.win_threshold
    render_arena_svg(
        rope_pos=st.session_state.rope_pos,
        win_threshold=max_q,
        team_a_name=f"TEAM A ({st.session_state.team_a_score}/{max_q})",
        team_b_name=f"TEAM B ({st.session_state.team_b_score}/{max_q})",
    )

    a_done = st.session_state.q_count_a >= max_q
    b_done = st.session_state.q_count_b >= max_q
    a_rem = max_q - st.session_state.q_count_a
    b_rem = max_q - st.session_state.q_count_b

    a_unbeatable = st.session_state.team_a_score > st.session_state.team_b_score + b_rem
    b_unbeatable = st.session_state.team_b_score > st.session_state.team_a_score + a_rem
    match_over = (a_done and b_done) or a_unbeatable or b_unbeatable

    if match_over:
        if not st.session_state.celebrated:
            st.balloons()
            st.session_state.celebrated = True
        if st.session_state.team_a_score > st.session_state.team_b_score:
            st.success(
                f"🏆 **TEAM A WINS ({st.session_state.team_a_score} vs {st.session_state.team_b_score})!** Click **Reset** to play again."
            )
        elif st.session_state.team_b_score > st.session_state.team_a_score:
            st.success(
                f"🏆 **TEAM B WINS ({st.session_state.team_b_score} vs {st.session_state.team_a_score})!** Click **Reset** to play again."
            )
        else:
            st.info(
                f"🤝 **MATCH TIED ({st.session_state.team_a_score} – {st.session_state.team_b_score})!** Click **Reset** to play again."
            )
        return

    if my_team == "A":
        render_team_panel("A", max_q)
    elif my_team == "B":
        render_team_panel("B", max_q)
    elif my_team == "SPECTATOR":
        st.info("👀 **Spectator Mode** — Watching live match between Team A and Team B.")
        sc1, sc2 = st.columns(2)
        with sc1:
            if not a_done:
                render_bilingual_card("🔵", st.session_state.q_count_a + 1, st.session_state.prob_a, max_q)
        with sc2:
            if not b_done:
                render_bilingual_card("🟡", st.session_state.q_count_b + 1, st.session_state.prob_b, max_q)
    else:
        col_a, col_b = st.columns(2)
        with col_a:
            render_team_panel("A", max_q)
        with col_b:
            render_team_panel("B", max_q)

if is_remote_room:
    @st.fragment(run_every=1.5)
    def live_remote_arena() -> None:
        render_battle_stage()

    live_remote_arena()
else:
    render_battle_stage()

render_footer()
