import streamlit as st
from src.ui import setup, scanner

setup("Scan Recruitment Message")
st.write(
    "Paste the full email or chat, including any fee warning and follow-up instructions. Remove personal details first."
)
scanner("Message", key="message_body")
