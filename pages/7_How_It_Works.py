import streamlit as st
from src.config import DISCLAIMER, MEDIUM, HIGH, ML_POINTS, WEIGHTS
from src.ui import setup

setup("How It Works")
st.subheader("1 · Give the scanner enough context")
st.write(
    "Include the employer, title, duties and recruitment message. Remove private details. Review the extracted text for missing sections and errors in names, dates or amounts."
)
st.subheader("2 · Read the evidence")
st.write(
    "The classifier compares wording with historical job postings. Separate rules look for language such as payment requests, account credentials or paid ratings. English is best supported. Selected Hindi and Hinglish phrases are covered."
)
with st.expander("How are points assigned?"):
    st.write(
        f"Each rule counts once. A suspicious classifier decision adds {ML_POINTS} points when a score is shown. Totals stop at 100. Report bands are Low 0–20, Mild 21–40, Suspicious 41–60, High 61–80 and Critical 81–100. Local summaries retain three legacy groups, Medium from {MEDIUM} and High from {HIGH}. These thresholds are heuristics."
    )
    st.table([{"Signal": k, "Points": v} for k, v in WEIGHTS.items()])
st.subheader("3 · Decide what to check")
st.write(
    "**Insufficient information** means important context is missing. Ask for details and scan again. A strong warning like a payment demand still takes priority."
)
st.write(
    "**Review** means the classifier alone raised a concern. Neither unscored outcome counts toward average points."
)
st.write(
    "**Low** means no major warning was detected. **Mild**, **Suspicious**, **High** and **Critical** indicate increasing concern. Follow the tailored checklist and independently confirm the employer in every case."
)
st.info(DISCLAIMER)
