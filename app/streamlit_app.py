"""open-tumor-board: the entry point. Sets up the page, checks the password if one is set, and
shows two tabs:

  - The finding (story.py): the walkthrough of analysis 02, in one scroll.
  - Tracker (tracker.py): the same analysis as a tool, recomputed live for any settings.

Both read results/, runs/*.ks.json, docs/ and assets/ only. Never opens data/private/.

Run:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import hmac
import os

import streamlit as st

DISCLAIMER = "Research prototype. Not medical advice."
CREDIT = "Data: Dan S. / openastrocytoma.com"

st.set_page_config(page_title="open-tumor-board · Dan's MRI trend", page_icon="🧠",
                   layout="wide", initial_sidebar_state="collapsed")


# ---------- optional password ------------------------------------------------------------------
# Off unless a password is set: `password = "..."` in the Streamlit Cloud app's Secrets, or the
# OTB_PASSWORD environment variable locally. The password never goes in the repo.
def demo_password() -> str | None:
    try:
        if "password" in st.secrets:
            return str(st.secrets["password"])
    except Exception:  # no secrets file at all
        pass
    return os.environ.get("OTB_PASSWORD") or None


def gate(password: str) -> None:
    """Stop every tab until the right password is entered (kept for this browser session)."""
    if st.session_state.get("unlocked"):
        return
    st.caption("Sundai Hack 153 · open-tumor-board")
    st.markdown("## Dan's MRI trend")
    st.markdown("This page is shared for review. Enter the password you were given.")
    with st.form("unlock"):
        given = st.text_input("Password", type="password")
        if st.form_submit_button("Open"):
            if hmac.compare_digest(given.encode(), password.encode()):
                st.session_state.unlocked = True
                st.rerun()
            st.error("That password doesn't match.")
    st.markdown(f"*{DISCLAIMER} {CREDIT}*")
    st.stop()


_pw = demo_password()
locked = bool(_pw) and not st.session_state.get("unlocked")
st.session_state["gated"] = bool(_pw)      # the first tab's QR card mentions the password then

# Pages are registered before the gate, so a link (or the QR code) to /tracker still opens the
# Tracker once the password is in. The tab bar stays hidden until then.
nav = st.navigation([st.Page("story.py", title="The finding", icon=":material/menu_book:", default=True),
                     st.Page("tracker.py", title="Tracker", icon=":material/monitoring:",
                             url_path="tracker")],
                    position="hidden" if locked else "top")
if _pw:
    gate(_pw)
nav.run()
