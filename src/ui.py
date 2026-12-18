"""Reusable components for the Streamlit pages."""
import os
from html import escape
from datetime import date

import streamlit as st
import plotly.graph_objects as go

from src import database
from src.chat_ui import launcher, forget_chat
from src.guidance import INSUFFICIENT, REVIEW
from src.config import ROOT, CSV, DISCLAIMER, MEDIUM, HIGH
from src.predict import load_model, predict
from src.report_generator import report

LOCAL = os.getenv("JOBSHIELD_LOCAL") == "1"
COLORS = {"Low": "#22C55E", "Medium": "#F59E0B", "High": "#EF4444",
          INSUFFICIENT: "#94A3B8", REVIEW: "#A78BFA"}
SAMPLES = {
    "Ordinary": dict(title="Data analyst intern", company="Example Labs Pvt Ltd",
                     description="Prepare weekly SQL reports and review dashboards with a mentor. Apply through our careers portal. We never charge a registration fee."),
    "Refundable verification": dict(title="Data analyst intern", company="Example Labs",
        description="To reserve your onboarding slot, complete a refundable verification of Rs. 1,499. It will be returned with your first stipend."),
    "Vague message": dict(title="", company="", description="We have a part-time opportunity. Reply if interested."),
    "Fraud disclaimer": dict(title="Software engineer", company="Example Labs",
        description="Develop and maintain Python APIs for our engineering team. We never ask you to pay a registration fee or share your OTP."),
    "Suspicious": dict(title="Online assistant", company="",
                       description="Guaranteed selection with no interview. Pay a registration fee of ₹2,000 today via UPI. Limited slots. Share your OTP on WhatsApp."),
}


def remember_appearance():
    # Widget keys belong to a page. Keep the preference across page changes.
    st.session_state.light_mode = st.session_state.appearance


def setup(title):
    st.set_page_config(page_title=f"{title} | JobShield AI", page_icon="🛡️", layout="wide")
    css = (ROOT / "assets/styles.css").read_text(encoding="utf-8-sig")
    light = st.session_state.get("light_mode", False)
    if light:
        css += (ROOT / "assets/light.css").read_text(encoding="utf-8-sig")
    st.html(f"<style>{css}</style>")
    st.toggle("Light mode", value=light, label_visibility="collapsed",
              key="appearance", on_change=remember_appearance)
    st.sidebar.markdown("**JobShield AI**  \nScan Before You Apply.")
    with st.sidebar:
        launcher("nav")
    groups = {
        "Main": [("app.py", "Home", "home"),
                 ("pages/1_Scan_Job.py", "Scan Job", "search"),
                 ("pages/2_Upload_PDF.py", "Upload Offer Letter", "upload_file")],
        "My activity": [("pages/4_History.py", "Scan History", "history"),
                        ("pages/3_Analytics.py", "Analytics", "bar_chart")],
        "Information": [("pages/7_How_It_Works.py", "How It Works", "help"),
                        ("pages/5_Model_Performance.py", "Model Performance", "monitoring"),
                        ("pages/6_About.py", "About", "info")],
    }
    for group, links in groups.items():
        st.sidebar.caption(group.upper())
        for path, label, icon in links:
            st.sidebar.page_link(path, label=label, icon=f":material/{icon}:")
    loaded = load_model()
    if loaded:
        st.sidebar.success(loaded[1]["model"] + " active")
    else:
        st.warning("Rule-Based Demo Mode · ML unavailable. " +
                   ("Dataset found. Run python -m src.train_model and restart." if CSV.exists()
                    else "See Model Performance for setup."))
    st.sidebar.caption("Local history enabled · saving optional" if LOCAL else "Persistent history disabled")
    st.sidebar.caption(DISCLAIMER)
    if title != "Home":
        st.html('<div class="brand">JOBSHIELD AI</div>')
        st.title(title)


def gauge(result):
    light = st.session_state.get("light_mode", False)
    color = COLORS[result["level"]]
    score = result["score"]
    fig = go.Figure(go.Pie(values=[score, 100-score], hole=.84, sort=False,
                            marker_colors=[color, "#dce4f2" if light else "#273249"], textinfo="none",
                            hoverinfo="skip", showlegend=False))
    fig.add_annotation(text=f"<b>{score}</b><br> / 100", showarrow=False,
                       font=dict(size=24, color="#142341" if light else "#F8FAFC"), x=.5, y=.5)
    fig.update_layout(height=195, margin=dict(l=5,r=5,t=5,b=5))
    st.plotly_chart(fig, config={"displayModeBar": False})
    st.html(f'<div style="text-align:center"><strong style="border:1px solid {color};padding:6px 16px;border-radius:18px">{result["level"]} Risk</strong></div>')


def show_result(result, fields):
    st.divider()
    st.header(result["headline"])
    launcher("result")
    if result["level"] == "Low":
        st.info("The employer is unverified. Confirm the vacancy independently before proceeding.")
    if result["level"] == INSUFFICIENT:
        st.info("No score assigned. Add the missing details below and scan again.")
    if result["level"] == REVIEW:
        st.warning("The model raised a concern without a major rule match. Check the context before drawing conclusions.")
    if any(f["severity"] == "High" for f in result["flags"]):
        st.error("Pause before sending money or sharing private credentials.")
    st.subheader("What should I do now?")
    for i, action in enumerate(result["actions"], 1):
        st.write(f"{i}. {action}")
    left, right = st.columns([1, 2])
    with left:
        if result["score"] is not None:
            gauge(result)
        else:
            with st.container(border=True):
                st.caption("ASSESSMENT")
                st.subheader(result["level"])
                st.caption("No numeric score")
    with right:
        st.subheader("ML prediction")
        st.write(result["ml"] + " · " + result["version"])
        if result["score"] is not None:
            st.caption(f'Rule points {sum(f["points"] for f in result["flags"])} · ML points {result["bonus"]} · Total capped at 100')
            st.caption(f"Low below {MEDIUM} · Medium {MEDIUM}–{HIGH-1} · High from {HIGH}. Points are not probabilities.")
        elif result["level"] == INSUFFICIENT:
            st.caption("The classifier may be unreliable for fragments. This result does not verify the offer.")
        if result["terms"]:
            with st.expander("What influenced the model?"):
                st.caption("Largest signed TF-IDF contributions. Positive terms push toward suspicious, negative toward ordinary. Intercept excluded.")
                st.dataframe([{"Term": t, "Contribution": round(v, 5)} for t,v in result["terms"]], hide_index=True)
    st.subheader("Rule-based findings")
    if not result["flags"]:
        st.info("No configured warnings matched. Verify the role independently.")
    for flag in result["flags"]:
        with st.container(border=True):
            points = f' · +{flag["points"]}' if result["score"] is not None else ""
            st.markdown(f'**{flag["name"]}** · {flag["severity"]}{points}')
            if flag["phrase"]:
                st.html("<mark>" + escape(flag["phrase"]) + "</mark>")
            st.write(flag["explanation"])

    st.download_button("Download PDF report", report(result, fields.get("title"), fields.get("company")),
                       "JobShield-report.pdf", "application/pdf", icon=":material/download:")
    st.caption(DISCLAIMER)


def scanner(source, initial="", key="description"):
    fields = {}
    prefix = "" if source == "Text" else key + "_"
    a, b = st.columns(2)
    fields["title"] = a.text_input("Job title", key=prefix+"title", max_chars=160, placeholder="Optional")
    fields["company"] = b.text_input("Company name", key=prefix+"company", max_chars=160, placeholder="Optional")
    if key not in st.session_state:
        st.session_state[key] = initial
    label = "Job description (required)" if source == "Text" else "Extracted text · review and edit"
    text = st.text_area(label, height=210 if source == "Text" else 310, key=key,
                        max_chars=50000, placeholder="Paste a posting or recruitment message…")
    st.caption(f"{len(text):,} / 50,000 characters")
    if source == "Text":
        with st.expander("Optional recruiter and role details"):
            cols = st.columns(2)
            for i, (name, label) in enumerate([("email","Recruiter email"), ("salary","Salary"),
                    ("location","Job location"), ("experience","Experience required"),
                    ("employment","Employment type")]):
                fields[name] = cols[i%2].text_input(label, key=name, max_chars=180)
    record = LOCAL and st.checkbox("Save summary locally", help="Only score, time, source, warning names and model result are stored.")
    signature = (source, text, fields)
    if "result" in st.session_state and st.session_state.result[0] != signature:
        st.session_state.pop("result")
        forget_chat()
    if st.button("Analyze Job", type="primary", icon=":material/search:"):
        try:
            with st.spinner("Checking the text…"):
                result = predict(text, **fields)
                if record:
                    database.save(source, result)
                    st.success("Summary saved on this device.")
                forget_chat()
                st.session_state["result"] = (signature, result)
        except ValueError as error:
            st.error(str(error))
            return
    previous = st.session_state.get("result")
    if previous and previous[0] == signature:
        show_result(previous[1], fields)


def filtered():
    if not LOCAL:
        st.info("History is disabled. For private local use, start with run_app.bat and opt in when scanning.")
        st.stop()
    df = database.history()
    if df.empty:
        st.info("No saved summaries yet. Select Save summary locally when analyzing a job.")
        st.stop()
    a,b = st.columns(2)
    dates = a.date_input("UTC dates", (date.fromisoformat(df.scanned_utc.min()[:10]),
                                      date.fromisoformat(df.scanned_utc.max()[:10])))
    level = b.selectbox("Outcome", ["All", *COLORS])
    if len(dates) != 2:
        st.stop()
    result = database.history(*dates, level)
    if result.empty:
        st.info("No scans match the filters.")
        st.stop()
    return result
