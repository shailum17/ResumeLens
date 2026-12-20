import base64
from html import escape
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parents[1] / "assets"
PATHS = {
    "resume": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 12h8m-8 4h5"/>',
    "job": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M2 12q10 4 20 0M12 12v3"/>',
    "lock": '<rect x="4" y="10" width="16" height="12" rx="3"/><path d="M7 10V7a5 5 0 1 1 10 0v3M12 15v2"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "skills": '<path d="M4 20V10m8 10V4m8 16v-6"/>',
    "tips": '<path d="M9 18h6m-5 4h4M9 15c0-3-4-3-4-7a7 7 0 1 1 14 0c0 4-4 4-4 7"/>',
}


def svg_image(svg):
    data = base64.b64encode(svg.encode()).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{data}" alt="">'


def icon(name):
    color = {"lock": "#a2b0c8", "skills": "#5cd8c6", "tips": "#f4bb68"}.get(name, "#a5a9ff")
    return svg_image(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
                     f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
                     f'stroke-linejoin="round">{PATHS[name]}</svg>')


def load_style():
    css = (ASSETS / "styles.css").read_text(encoding="utf-8")
    graphic = base64.b64encode((ASSETS / "upload.svg").read_bytes()).decode("ascii")
    st.html("<style>" + css.replace("UPLOAD_ART", graphic) + "</style>")


@st.dialog("How it works")
def show_help():
    st.markdown("""
**1. Check the text**  
Upload a text-based PDF, DOCX or TXT file up to 5 MB. Correct the preview if a column or heading was misread.

**2. Review the job posting**  
Paste the full description. Check the required and preferred skills. Unclassified skills stay out of the skill scores until you assign them.

**3. Compare the documents**  
The score combines required skills (40%), text similarity (30%), preferred skills (10%), keywords (10%) and core sections (10%). Unavailable categories are excluded.

**4. Revise and download**  
Review the evidence and save a PDF. A score measures wording and structure. It cannot predict a hiring decision.
    """)
    st.caption("Processing runs on the machine hosting this app. The app keeps your input in this session and uses no external AI service.")


def clear_session():
    generation = st.session_state.get("generation", 0)
    st.session_state.clear()
    st.session_state.generation = generation + 1


def header():
    with st.container(key="navbar", horizontal=True, vertical_alignment="center", wrap=False):
        with st.container(width="stretch"):
            logo = (ASSETS / "logo.svg").read_text(encoding="utf-8")
            st.html(f'<div class="brand">{svg_image(logo)}<span>Resume<b>Lens</b></span></div>')
        if st.button("How it works", type="tertiary", icon=":material/help_outline:", key="help"):
            show_help()
        st.button("Clear session", type="tertiary", icon=":material/delete_outline:", key="clear",
                  on_click=clear_session)


def heading(title, subtitle):
    st.html(f'<div class="hero"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>')


def panel_title(image, label):
    st.html(f'<div class="panel-title"><span>{icon(image)}</span>{escape(label)}</div>')


def tags(names, kind="neutral", empty="None"):
    tags_html = "".join(f'<span class="tag {kind}">{escape(s)}</span>' for s in names)
    if tags_html:
        st.html(f'<div class="tags">{tags_html}</div>')
    else:
        st.caption(empty)
