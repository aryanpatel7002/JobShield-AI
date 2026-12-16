import hashlib

import streamlit as st

from src.pdf_parser import extract
from src.ui import scanner, setup

setup("Upload Offer Letter")
st.caption("Processed in memory on the app host. Upload only documents you are comfortable sharing with that host.")
file = st.file_uploader("Text PDF · 5 MB maximum · up to 15 pages", type="pdf")
if file:
    data = file.getvalue()
    try:
        with st.spinner("Reading selectable text…"):
            text = extract(data)
    except ValueError as error:
        st.error(str(error))
        st.stop()
    st.info("Review the extracted text below. Scanned or graphical sections may be missing.")
    scanner("PDF", text, hashlib.sha256(data).hexdigest())
