import streamlit as st
from src.ui import setup
from src.config import DISCLAIMER

setup("About JobShield AI")
st.subheader("Scan Before You Apply.")
st.write(DISCLAIMER)
st.write("Built for students and first-time applicants. JobShield checks language. It cannot confirm a company’s identity, verify a domain or authenticate an offer letter.")
st.write("Historical English ads may underrepresent present-day Indian scams. Quoted warnings, unfamiliar phrasing, different languages and incomplete documents can lead to mistakes.")
st.subheader("Your information")
st.write("Text, images and documents are processed on the machine running this app. Local history saves summaries by default. Storing a redacted report requires a separate opt-in. Avoid using private documents on shared deployments.")
st.link_button("View dataset on Kaggle", "https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction")
