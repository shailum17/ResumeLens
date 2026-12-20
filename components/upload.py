"""Upload, edit and review inputs before scoring."""
from dataclasses import replace
from html import escape
from pathlib import Path

import streamlit as st

from src.jd_parser import parse_job
from src.resume_parser import InputError, SECTIONS, parse_resume, review_resume
from src.skill_extractor import CATEGORIES
from .layout import heading, icon, panel_title, tags

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def remove_resume():
    state = st.session_state
    for key in ("document", "filename", "preview", "sections", "word_count", "upload_error", "error"):
        state.pop(key, None)
    state.generation += 1


def set_resume(name, data):
    state = st.session_state
    remove_resume()
    try:
        state.document = parse_resume(name, data)
    except InputError as exc:
        state.upload_error = str(exc)
        return
    state.filename = name
    state.preview = state.document.text
    update_preview()


def upload_changed(key):
    file = st.session_state.get(key)
    if file:
        set_resume(file.name, file.getvalue())


def update_job():
    state = st.session_state
    parsed = parse_job(state.posting)
    state.required = parsed["required"]
    state.preferred = parsed["preferred"]
    state.pop("error", None)


def update_preview():
    state = st.session_state
    review = review_resume(state.preview)
    state.sections = review["sections"]
    state.word_count = review["words"]
    state.pop("error", None)


def try_sample():
    set_resume("sample_resume.pdf", (SAMPLES / "sample_resume.pdf").read_bytes())
    if not st.session_state.get("posting", "").strip():
        st.session_state.posting = (SAMPLES / "sample_jd.txt").read_text(encoding="utf-8")
        update_job()


def run_analysis():
    from src.scoring import analyze

    state = st.session_state
    if "document" not in state:
        state.error = "Upload a resume or try the sample to get started."
        return
    try:
        state.result = analyze(
            replace(state.document, text=state.preview), state.posting,
            required=state.required, preferred=state.preferred, sections=state.sections,
        )
        state.pop("error", None)
        # Streamlit discards the widget keys when a view is hidden.
        state.draft = {k: state[k] for k in ("preview", "posting", "sections", "required", "preferred")}
    except InputError as exc:
        state.error = str(exc)


def resume_panel():
    state = st.session_state
    with st.container(key="resume_panel"):
        with st.container(horizontal=True, vertical_alignment="center", wrap=False):
            with st.container(width="stretch"):
                panel_title("resume", "Your resume")
            if "document" in state:
                st.button("Remove", type="tertiary", icon=":material/close:", on_click=remove_resume)
        if "document" not in state:
            key = f"upload_{state.generation}"
            st.file_uploader("Upload a resume", type=["pdf", "docx", "txt"], label_visibility="collapsed",
                             key=key, on_change=upload_changed, args=(key,))
            if state.get("upload_error"):
                st.error(state.upload_error)
            return
        st.html(f'<div class="filename">{escape(state.filename)} &nbsp; · &nbsp; '
                f'{state.word_count} words · Editable preview</div>')
        st.text_area("Editable resume preview", key="preview", height=231, on_change=update_preview,
                     label_visibility="collapsed")
        for warning in state.document.warnings:
            st.warning(warning)
        with st.expander("Review detected sections"):
            st.caption("Edit the preview above to correct text. Adjust any section labels we missed.")
            st.multiselect("Resume sections", SECTIONS, key="sections")


def job_panel():
    state = st.session_state
    with st.container(key="job_panel"):
        with st.container(horizontal=True, vertical_alignment="center", wrap=False):
            with st.container(width="stretch"):
                panel_title("job", "Job description")
            if state.posting.strip():
                st.button("Clear", type="tertiary", key="clear_job", on_click=clear_posting)
        height = 272 if "document" in state and state.posting.strip() else 297
        st.text_area("Job description", key="posting", height=height, max_chars=50000, on_change=update_job,
                     label_visibility="collapsed",
                     placeholder="Paste the full job description here, including responsibilities, required skills, and preferred qualifications…")
        if state.posting.strip():
            job = parse_job(state.posting)
            label = f"Review skills · {len(state.required)} required, {len(state.preferred)} preferred"
            unassigned = sorted(set(job["sources"]) - set(state.required + state.preferred))
            with st.expander(label, expanded=bool(unassigned)):
                if unassigned:
                    st.caption("Unclear priority. Assign these skills below or leave them unscored.")
                    tags(unassigned, "warn")
                st.multiselect("Required skills", sorted(CATEGORIES), key="required")
                st.multiselect("Preferred skills", sorted(CATEGORIES), key="preferred")
                if job["manual"]:
                    st.caption("Verify experience and education manually.")
                    for item in job["manual"]:
                        st.text(item)
                if not job["sources"]:
                    st.caption("No known skills detected. Check the text or add skills above.")


def clear_posting():
    st.session_state.posting = ""
    update_job()


def show_inputs():
    state = st.session_state
    for key, value in {"generation": 0, "posting": "", "required": [], "preferred": []}.items():
        state.setdefault(key, value)

    with st.container(key="intro", horizontal=True, vertical_alignment="center"):
        with st.container(width="stretch"):
            heading("Resume matcher", "Compare your resume with a job description to find skill gaps and get tailored feedback.")
        if "document" not in state:
            st.button("Try sample resume", icon=":material/auto_awesome:", key="sample", on_click=try_sample)

    with st.container(key="inputs"):
        left, right = st.columns(2, gap="medium")
        with left:
            resume_panel()
        with right:
            job_panel()
    if state.get("error"):
        st.error(state.error)
    with st.container(key="actions", horizontal=True, vertical_alignment="center"):
        with st.container(width="stretch"):
            st.html(f'<div class="privacy">{icon("lock")}<span>Processed on this app’s server. '
                    'Your documents stay in this session only.</span></div>')
        st.button("Analyze resume", key="analyze", type="primary", icon=":material/arrow_forward:",
                  icon_position="right", on_click=run_analysis)
    if "document" not in state and not state.posting:
        features = [
            ("target", "Match score", "See how your score is calculated."),
            ("skills", "Skill gaps", "Spot missing skills and keywords."),
            ("tips", "Revision tips", "Get specific edits in a PDF report."),
        ]
        st.html('<div class="features">' + "".join(
            f'<div class="feature">{icon(svg)}<div><b>{title}</b><span>{hint}</span></div></div>'
            for svg, title, hint in features) + '</div>')
