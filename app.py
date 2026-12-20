"""Streamlit Community Cloud entry point for JobShield AI V4."""

import streamlit as st

from src.ui import setup, SAMPLES, LOCAL
from src.config import DISCLAIMER
from src.predict import load_model
from src.database import history
from src.chat_ui import launcher

setup("Home")
st.html("""
<section class="banner">
<div class="brand">JobShield AI &nbsp; / &nbsp; Scan Before You Apply.</div>
<h1>Is Your Job Offer Safe?</h1>
<p>Check a posting for warning signs and see which phrases contributed to its score.</p>
<svg viewBox="0 0 300 300" fill="none" aria-hidden="true">
<g stroke="#22D3EE" opacity=".27">
<circle cx="150" cy="150" r="143"/><circle cx="150" cy="150" r="117" stroke-dasharray="3 6"/>
<circle cx="150" cy="150" r="94"/><path d="M150 0V300M0 150H300"/>
</g>
<path d="M150 52Q196 81 230 83V149Q230 210 150 251Q70 210 70 149V83Q104 81 150 52Z"
 stroke="#22D3EE" stroke-width="4" fill="#252953"/>
<path d="M111 148L139 175L192 119" stroke="#F8FAFC" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="250" cy="90" r="6" fill="#6366F1"/></svg></section>
""")

a,b = st.columns(2)
if a.button("Scan Job", icon=":material/search:", type="primary", width="stretch"):
    st.switch_page("pages/1_Scan_Job.py")
if b.button("Upload Offer Letter", icon=":material/upload_file:", width="stretch"):
    st.switch_page("pages/2_Upload_PDF.py")
if load_model():
    st.caption("●  Model online  ·  " + load_model()[1]["model"] + "  ·  English model · Selected Hindi and Hinglish rules")
launcher("home")
st.subheader("How it works")
for col, title, detail in zip(st.columns(3),
        ["01   Add an offer", "02   Inspect signals", "03   Verify details"],
        ["Paste a posting or upload a photo, PDF, Word or text file.",
         "Read the warnings or see which details are missing.",
         "Use the action list to check claims with the employer."]):
    with col.container(border=True):
        st.markdown("**" + title + "**")
        st.caption(detail)
st.subheader("Key features")
st.write("Evidence highlights   ·   Salary checks   ·   Employer details   ·   PDF reports   ·   Optional local trends")
with st.expander("Explore sample messages (synthetic)"):
    for label, sample in SAMPLES.items():
        st.markdown("**" + label + "**")
        st.write(sample["description"])
    st.caption("Choose any example on Scan Job and select Load Sample.")
if LOCAL:
    recent = history().head(10)
    if not recent.empty:
        st.subheader("Recent local activity")
        st.write(f'{len(recent)} recent summaries · {sum(recent.level == "High")} high risk · {recent.score.isna().sum()} unscored')
st.caption(DISCLAIMER)

