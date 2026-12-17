import hashlib
from pathlib import Path

import streamlit as st

from src.config import MAX_UPLOAD_MB
from src.documents import FORMATS, read_upload
from src.ui import scanner, setup
from src.chat_ui import forget_chat

setup("Upload Offer Letter")
st.write("Choose a photo, PDF or Word document. Review the text before scanning.")
st.caption(f"JPG, JPEG, PNG, PDF, DOC or DOCX · {MAX_UPLOAD_MB} MB per file · PDFs up to 15 pages")
st.caption("Files are processed on the app host. Remove personal details before using the public demo.")
file = st.file_uploader("Offer letter", type=FORMATS)
if not file:
    st.session_state.pop("letter_preview", None)
    if st.session_state.get("result", ((None,),))[0][0] != "Text":
        if st.session_state.pop("result", None):
            forget_chat()
else:
    data = file.getvalue()
    source = Path(file.name).suffix[1:].upper()
    key = source + hashlib.sha256(data).hexdigest()
    # Never share user uploads or OCR text through a global cache.
    if st.session_state.get("letter_preview", (None,))[0] != key:
        st.session_state.pop("letter_preview", None)
        st.session_state.pop("result", None)
        forget_chat()
        try:
            with st.spinner("Reading the document… Photos and scans may take a moment."):
                text, notice = read_upload(file.name, data)
        except ValueError as error:
            st.error(str(error))
            st.stop()
        st.session_state.letter_preview = (key, text, notice)
    _, text, notice = st.session_state.letter_preview
    if notice:
        st.info(notice)
    scanner(source, text, key)
