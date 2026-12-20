"""Streamlit entry point. Run from the repository root."""
import streamlit as st

from components.layout import ASSETS, header, load_style
from components.upload import show_inputs

st.set_page_config(page_title="ResumeLens | Resume matcher", page_icon=str(ASSETS / "logo.svg"), layout="wide")
load_style()
header()
if "result" in st.session_state:
    from components.dashboard import show_dashboard

    show_dashboard(st.session_state.result)
else:
    show_inputs()
