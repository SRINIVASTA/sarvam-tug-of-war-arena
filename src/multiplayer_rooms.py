import io
import random
import string
import qrcode
import streamlit as st

@st.cache_resource
def get_room_store() -> dict:
    return {}

def create_room(stream: str, lang_label: str, win_threshold: int, prob_a, prob_b) -> str:
    rooms = get_room_store()
    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    rooms[code] = {
        "stream": stream,
        "lang_label": lang_label,
        "win_threshold": win_threshold,
        "rope_pos": 0,
        "team_a_score": 0,
        "team_b_score": 0,
        "q_count_a": 0,
        "q_count_b": 0,
        "prob_a": prob_a,
        "prob_b": prob_b,
        "team_a_claimed": False,
        "team_b_claimed": False,
    }
    return code

def generate_join_qr(base_url: str, room_code: str) -> bytes:
    join_url = f"{base_url.rstrip('/')}/?room={room_code}"
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(join_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#00f5d4", back_color="#0b0f19")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
