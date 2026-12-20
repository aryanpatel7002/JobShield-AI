import streamlit as st

from src.ui import SAMPLES, setup, scanner
from src.chat_ui import forget_chat


def reset(sample=None):
    forget_chat()
    st.session_state.pop("field_defaults", None)
    for name in list(st.session_state):
        if name.startswith("meta_"):
            st.session_state.pop(name)
    for key in ["title","company","description","salary","email","location","experience","employment","result"]:
        st.session_state.pop(key, None)
    if sample:
        st.session_state.update(SAMPLES[sample])


setup("Scan Job")
a,b,c = st.columns([2,1,1], vertical_alignment="bottom")
choice = a.selectbox("Synthetic demonstration", list(SAMPLES))
b.button("Load Sample", on_click=reset, args=(choice,), width="stretch")
c.button("Clear Form", on_click=reset, width="stretch")
scanner("Text")
