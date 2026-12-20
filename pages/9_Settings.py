import streamlit as st
from src.ui import setup, LOCAL
from src.chat_ui import forget_chat

setup("Settings & Privacy")
st.subheader("Scan history")
st.info(
    "Private local mode. Saving is optional for each scan."
    if LOCAL
    else "Saving is disabled on this host."
)
st.write(
    "Uploads are read on the app host. Text and generated reports stay in the current session unless you explicitly save a report locally. Scans use local models and never follow embedded links."
)
st.write("Use the sun or moon to change appearance. Close the tab after using a shared device.")
if st.button("Forget this session"):
    forget_chat()
    for name in list(st.session_state):
        if name not in ("appearance", "light_mode"):
            del st.session_state[name]
    st.switch_page("app.py")
if LOCAL:
    st.page_link("pages/4_History.py", label="Review or delete saved scans")
st.subheader("Fraud awareness")
st.write(
    "Check the vacancy on the official careers page and call HR using a number you find independently. Ask about duties, pay and the selection process. Pause if anyone demands a transfer, OTP or password."
)
st.write(
    "A company registration cannot confirm who sent an offer. JobShield checks the document offline. It cannot confirm a recruiter's authority. Checking signing certificates requires a configured local trust store."
)
