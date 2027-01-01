"""ASGI entrypoint for hosted publishing.

Vercel's Python runtime loads the top-level ``app`` object. Streamlit 1.69
exposes the dashboard as an ASGI application through ``st.App``.
"""

from pathlib import Path

import streamlit as st

SCRIPT = Path(__file__).resolve().parent / "dashboard" / "app.py"
app = st.App(str(SCRIPT))
