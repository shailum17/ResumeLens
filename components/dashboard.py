from html import escape

import streamlit as st

from src.report_generator import generate_report
from src.resume_parser import CORE, SECTIONS
from src.scoring import Analysis
from src.visualization import skill_chart
from .layout import heading, tags


def edit_inputs():
    state = st.session_state
    state.update(state.pop("draft"))
    state.word_count = state.pop("result").health["words"]


def summary(result):
    keyword = result.components[3].score
    keyword_value = f"{keyword:.0f}%" if keyword is not None else "N/A"
    st.html(f"""
        <div class="summary">
          <div class="score-cell">
            <div class="ring" style="--score:{result.score}%"><strong>{result.score:.2f}</strong></div>
            <div><b>Match score</b><span>{result.label}</span></div>
          </div>
          <div class="stat found"><strong>{len(result.matched)}</strong><span>Skills matched</span></div>
          <div class="stat gap"><strong>{len(result.missing)}</strong><span>Skills not found</span></div>
          <div class="stat"><strong>{keyword_value}</strong><span>Keyword coverage</span></div>
        </div>
    """)


def breakdown(result):
    parts = []
    for component in result.components:
        percent = f"{component.score:.2f}%" if component.score is not None else "N/A"
        points = f"{component.points:.2f}" if component.points is not None else "Excluded"
        parts.append(
            f'<div class="score-row"><span>{component.name}</span><span>{component.weight}%</span>'
            f'<span>{percent}</span><b>{points}</b></div>'
        )
    st.html(f"""
        <div class="rl-card">
          <div class="rl-title">Score breakdown</div>
          <div class="score-row score-head"><span>Component</span><span>Weight</span><span>Score</span><span>Points</span></div>
          {''.join(parts)}
          <div class="explain">Multiply each score by its weight and divide by {result.available_weight},
          the sum of the available weights. Total points are rounded at the end.</div>
        </div>
    """)


def overview(result):
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        breakdown(result)
    with right, st.container(key="chart_card"):
        st.html('<div class="rl-title">Skill coverage</div>')
        if result.matched or result.missing:
            st.plotly_chart(skill_chart(result), theme=None, width="stretch", config={"displayModeBar": False})
            if result.required["missing"]:
                st.caption("Required skills to check first")
                tags(result.required["missing"], "warn")
            else:
                st.caption("No missing required skills identified. Review the skill groups for accuracy.")
        else:
            st.write("No required or preferred skills were assigned. Edit the job requirements to add them.")
    st.caption("This score measures document overlap. It cannot predict an employer’s screening score or a hiring decision.")


def show_skills(result):
    left, right = st.columns(2, gap="medium")
    with left:
        for label, group in [("Required", result.required), ("Preferred", result.preferred)]:
            n = len(group["matched"])
            total = n + len(group["missing"])
            st.subheader(f"{label} skills", anchor=False)
            if not total:
                st.caption("No skills assigned. This score is excluded.")
                continue
            st.caption(f"{n} of {total} matched")
            tags(group["matched"], "good")
            st.caption("Not found in the reviewed resume")
            tags(group["missing"], "warn")
        st.write("Additional resume skills")
        tags(result.additional)
        if result.job["unclear"]:
            st.write("Unclassified job skills")
            tags(result.job["unclear"])
    with right:
        if result.matched or result.missing:
            st.subheader("Skills by category", anchor=False)
            st.plotly_chart(skill_chart(result, by_category=True), theme=None, width="stretch",
                            config={"displayModeBar": False})
        st.subheader("Check the evidence", anchor=False)
        options = sorted(set(result.matched + result.missing + result.additional + result.job["unclear"]))
        if options:
            selected = st.selectbox("Inspect a skill", options)
            st.caption("Job description")
            st.text(result.job["sources"].get(selected, "No matching text in the posting."))
            found = result.health["evidence"].get(selected, {})
            for section, text in found.items():
                st.caption("Resume · " + section)
                st.text(text)
            if not found:
                st.caption("No mention detected in the resume. Check spelling and aliases.")
        else:
            st.caption("No skill mentions detected.")
    if result.job["manual"]:
        st.subheader("Verify manually", anchor=False)
        for item in result.job["manual"]:
            st.text(item)


def show_keywords(result):
    st.subheader("Role keywords", anchor=False)
    st.caption("Up to 15 distinct terms from the posting, ranked by frequency after removing known skills and common filler words.")
    for label, key, kind in [("Matched", "matched", "good"), ("Not found", "missing", "warn")]:
        st.write(f"{label} ({len(result.keywords[key])})")
        tags(result.keywords[key], kind)
    st.caption("Wording can vary. Add a term only when it accurately describes your work.")


def show_health(result):
    health = result.health
    a, b = st.columns(2, gap="medium")
    with a:
        st.subheader("Section checks", anchor=False)
        for label, sections in (("Core sections", CORE), ("Optional sections", [s for s in SECTIONS if s not in CORE])):
            st.caption(label)
            for section in sections:
                present = section in health["sections"]
                kind = "good" if present else "warn" if section in CORE else "neutral"
                status = "Detected" if present else "Check" if section in CORE else "Optional"
                st.html(f'<div class="check-line">{section}<span class="tag {kind}">{status}</span></div>')
    with b:
        st.subheader("Document details", anchor=False)
        pages = f"{result.pages} PDF page" + ("s" if result.pages != 1 else "") if result.pages else "Page count unavailable for this format"
        st.write(f"{health['words']} words · {pages}")
        st.caption("Action verbs found")
        tags(health["verbs"])
        st.caption("Terms used four or more times")
        tags([f"{term} × {n}" for term, n in health["repeated"].items()], "warn")
        for warning in result.warnings:
            st.warning(warning)
        st.caption("Only the four core checks affect section completeness. Headings and contact patterns are clues. Confirm them in the editable preview.")


def show_dashboard(result: Analysis):
    with st.container(key="intro", horizontal=True, vertical_alignment="center"):
        with st.container(width="stretch"):
            heading("Match results", f"{st.session_state.filename}   ·   {result.created:%d %B %Y}")
        st.button("Edit inputs", key="edit", icon=":material/edit:", on_click=edit_inputs)
    summary(result)
    tabs = st.tabs(["Overview", "Skills", "Keywords", "Recommendations", "Resume health", "Export"])
    with tabs[0]:
        overview(result)
    with tabs[1]:
        show_skills(result)
    with tabs[2]:
        show_keywords(result)
    with tabs[3]:
        for n, (title, body) in enumerate(result.tips, 1):
            st.html(f'<div class="tip"><span>{n:02}</span><div><b>{escape(title)}</b><p>{escape(body)}</p></div></div>')
    with tabs[4]:
        show_health(result)
    with tabs[5]:
        st.subheader("Download your match report", anchor=False)
        st.write("Save your score breakdown, skill comparison, keywords, section checks and suggested revisions.")
        st.download_button("Download PDF", generate_report(result), file_name=f"ResumeLens-{result.created}.pdf",
                           mime="application/pdf", icon=":material/download:", on_click="ignore")
        st.caption("Save the report before clearing the session. The app keeps no history.")
