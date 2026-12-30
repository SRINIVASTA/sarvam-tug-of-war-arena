import streamlit as st

from src.config import DEFAULT_CONFIG
from src.models import ProcessedDocument
from src.pdf_engine import PDFProcessingError, process_pdf_bytes
from src.ui_renderer import build_reader_html

st.set_page_config(page_title="FocusReader • Enterprise Edition", layout="wide")

st.markdown(
    """
<style>
    .block-container {
        padding-top: 0.6rem;
        padding-bottom: 2.5rem;
        max-width: 100%;
    }
    header[data-testid="stHeader"] {
        display: none;
    }
    /* Centered Hero Title */
    .hero-header {
        text-align: center;
        margin-bottom: 0.45rem;
    }
    .hero-title {
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #f8fafc;
        margin: 0;
        display: inline-flex;
        align-items: center;
        gap: 8px;
    }
    .hero-badge {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        padding: 2px 8px;
        border-radius: 999px;
        background: rgba(255, 75, 75, 0.16);
        color: #ff6b6b;
        border: 1px solid rgba(255, 75, 75, 0.35);
    }
    /* Compact PDF Uploader */
    div[data-testid="stFileUploader"] section {
        padding: 0.35rem 0.75rem;
        min-height: 44px;
        border-radius: 8px;
    }
    div[data-testid="stFileUploader"] section > div {
        padding: 0;
    }
    div[data-testid="stFileUploader"] small {
        display: none;
    }
    /* Brand Footer */
    .brand-footer {
        position: fixed;
        bottom: 0;
        left: 0;
        right: 0;
        background: rgba(14, 17, 23, 0.92);
        backdrop-filter: blur(8px);
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        padding: 6px 16px;
        text-align: center;
        font-size: 0.78rem;
        color: #cbd5e1;
        z-index: 999;
    }
    .brand-footer a {
        color: #60a5fa;
        text-decoration: none;
        font-weight: 500;
    }
    .brand-footer a:hover {
        text-decoration: underline;
    }
    .footer-separator {
        margin: 0 8px;
        color: #64748b;
    }
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Rendering pages, Table of Contents & visual lines...")
def get_cached_document(pdf_bytes: bytes) -> ProcessedDocument:
    return process_pdf_bytes(pdf_bytes, DEFAULT_CONFIG)


def render_footer() -> None:
    footer_html = """
    <div class="brand-footer">
        <span>🎯 <strong>FocusReader • Enterprise Edition</strong> • Built by <strong>T A Srinivas (Srinivasta)</strong> • Tanakala AI Solutions</span>
        <span class="footer-separator">|</span>
        <a href="https://www.linkedin.com/in/srinivas-t-a-557637119/" target="_blank" rel="noopener noreferrer">LinkedIn</a>
        <span class="footer-separator">•</span>
        <a href="https://srinivasta.github.io" target="_blank" rel="noopener noreferrer">Website</a>
        <span class="footer-separator">•</span>
        <a href="mailto:tasrinivass@gmail.com">Email</a>
    </div>
    """
    st.markdown(footer_html, unsafe_allow_html=True)


def main() -> None:
    st.markdown(
        """
        <div class="hero-header">
            <h1 class="hero-title">
                FocusReader <span class="hero-badge">Enterprise Edition</span>
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([1.3, 1.4, 1.3])
    with center_col:
        uploaded_file = st.file_uploader(
            "Open PDF",
            type=["pdf"],
            label_visibility="collapsed",
        )

    if not uploaded_file:
        _, info_col, _ = st.columns([1, 2, 1])
        with info_col:
            st.info(
                "Upload a PDF above to launch FocusReader with original page layout, "
                "1/3/5 line focus, Dim/Ruler, Margin Crop, TOC, Shift-to-Peek, and Auto-Scroll WPM."
            )
        render_footer()
        return

    try:
        doc = get_cached_document(uploaded_file.getvalue())
    except PDFProcessingError as err:
        st.error(str(err))
        render_footer()
        return

    if not doc.lines:
        st.warning("No selectable text lines detected in this PDF (it may be a scanned image).")
        render_footer()
        return

    reader_html = build_reader_html(doc=doc, filename=uploaded_file.name)
    st.iframe(reader_html, height=DEFAULT_CONFIG.viewport_height)
    render_footer()


if __name__ == "__main__":
    main()
