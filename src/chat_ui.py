"""Session-only chat. Never render user questions as HTML or Markdown."""

import streamlit as st

from src.assistant import HELLO, answer, language
from src.config import ROOT

LOGO = (ROOT / "assets/shield.svg").read_text(encoding="utf-8-sig")


def forget_chat():
    st.session_state.pop("shield_messages", None)


@st.dialog("Ask Shield")
def chat():
    current = st.session_state.get("result")
    result = current[1] if current else None
    history = st.session_state.setdefault("shield_messages", [])
    mode = st.radio(
        "Language",
        ["Auto", "English", "Hinglish"],
        horizontal=True,
        label_visibility="collapsed",
        index=st.session_state.get("shield_mode", 0),
    )
    st.session_state.shield_mode = ["Auto", "English", "Hinglish"].index(mode)
    hi = language("", mode, history[-1][2] if history else False)
    with st.container(horizontal=True, vertical_alignment="center"):
        st.image(LOGO, width=68)
        with st.container(width=320):
            st.write(HELLO[hi])
    st.caption(
        ("Latest scan · " + result.get("band", result["level"]) if result else "No active scan")
        + "  ·  Rule-based chat  ·  Keep personal details private"
    )
    prompts = (
        ["Safe hai?", "Fees du?", "Ab kya karun?"] if hi else ["Why?", "Should I pay?", "Next steps"]
    )
    question = None
    with st.container(horizontal=True, gap=None):
        for prompt in prompts:
            if st.button(prompt):
                question = prompt
        if st.button("Clear", icon=":material/delete_outline:"):
            history.clear()
    messages = st.container()
    typed = st.chat_input("Ask in English or Hinglish…", max_chars=500)
    question = (typed or question or "").strip()
    if question:
        hi = language(question, mode, hi)
        history.append((question, answer(question, result, hi), hi))
        del history[:-10]
    with messages:
        if len(history) > 1:
            with st.expander("Earlier messages"):
                for user, reply, _ in history[:-1]:
                    st.text(user)
                    st.text(reply)
        for user, reply, _ in history[-1:]:
            with st.chat_message("user"):
                st.text(user)
            with st.chat_message("assistant", avatar=":material/shield:"):
                st.text(reply)


def launcher(key):
    with st.container(horizontal=True, vertical_alignment="center", key="shield_" + key):
        st.image(LOGO, width=48)
        label = {
            "nav": "Ask Shield",
            "home": "Chat in English or Hinglish",
            "result": "Ask Shield about this result",
        }[key]
        if st.button(label, key="ask_" + key):
            chat()
