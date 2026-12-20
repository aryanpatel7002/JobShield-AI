"""Reusable components for the Streamlit pages."""

import os
from html import escape
from datetime import date

import streamlit as st


from src import database
from src.document_analyzer import LABELS, extract_fields
from src.employer_verifier import MCA, GST
from src.chat_ui import launcher, forget_chat
from src.guidance import INSUFFICIENT, REVIEW
from src.config import APP_VERSION, ROOT, CSV, DISCLAIMER, MEDIUM, HIGH
from src.predict import load_model, predict
from src.report_generator import report

LOCAL = os.getenv("JOBSHIELD_LOCAL") == "1"
COLORS = {
    "Low": "#22C55E",
    "Mild": "#C99512",
    "Suspicious": "#EC7725",
    "Critical": "#D32547",
    "Medium": "#F59E0B",
    "High": "#EF4444",
    INSUFFICIENT: "#94A3B8",
    REVIEW: "#A78BFA",
}
SAMPLES = {
    "Ordinary": dict(
        title="Data analyst intern",
        company="Example Labs Pvt Ltd",
        description="Prepare weekly SQL reports and review dashboards with a mentor. Apply through our careers portal. We never charge a registration fee.",
    ),
    "Refundable verification": dict(
        title="Data analyst intern",
        company="Example Labs",
        description="To reserve your onboarding slot, complete a refundable verification of Rs. 1,499. It will be returned with your first stipend.",
    ),
    "Vague message": dict(
        title="", company="", description="We have a part-time opportunity. Reply if interested."
    ),
    "Fraud disclaimer": dict(
        title="Software engineer",
        company="Example Labs",
        description="Develop and maintain Python APIs for our engineering team. We never ask you to pay a registration fee or share your OTP.",
    ),
    "Suspicious": dict(
        title="Online assistant",
        company="",
        description="Guaranteed selection with no interview. Pay a registration fee of ₹2,000 today via UPI. Limited slots. Share your OTP on WhatsApp.",
    ),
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
    st.toggle(
        "Light mode",
        value=light,
        label_visibility="collapsed",
        key="appearance",
        on_change=remember_appearance,
    )
    st.sidebar.markdown(f"**JobShield AI** · {APP_VERSION}  \nScan Before You Apply.")
    with st.sidebar:
        launcher("nav")
    groups = {
        "Main": [
            ("app.py", "Home", "home"),
            ("pages/1_Scan_Job.py", "Scan Job", "search"),
            ("pages/8_Scan_Message.py", "Scan Message", "chat"),
            ("pages/2_Upload_PDF.py", "Upload Offer Letter", "upload_file"),
        ],
        "My activity": [
            ("pages/4_History.py", "Scan History", "history"),
            ("pages/3_Analytics.py", "Analytics", "bar_chart"),
        ],
        "Information": [
            ("pages/7_How_It_Works.py", "How It Works", "help"),
            ("pages/5_Model_Performance.py", "Model Performance", "monitoring"),
            ("pages/9_Settings.py", "Settings & Privacy", "settings"),
            ("pages/6_About.py", "About", "info"),
        ],
    }
    for group, links in groups.items():
        st.sidebar.caption(group.upper())
        for path, label, icon in links:
            st.sidebar.page_link(path, label=label, icon=f":material/{icon}:")
    loaded = load_model()
    if loaded:
        st.sidebar.success(loaded[1]["model"] + " active")
    else:
        st.warning(
            "Rule-Based Demo Mode · ML unavailable. "
            + (
                "Dataset found. Run python -m src.train_model and restart."
                if CSV.exists()
                else "See Model Performance for setup."
            )
        )
    st.sidebar.caption(
        "Local history enabled · saving optional" if LOCAL else "Persistent history disabled"
    )
    st.sidebar.caption(DISCLAIMER)
    if title != "Home":
        st.html('<div class="brand">JOBSHIELD AI</div>')
        st.title(title)


def gauge(result):
    light = st.session_state.get("light_mode", False)
    color = {
        "Critical": "#dc2626",
        "High": "#ef4444",
        "Suspicious": "#ea580c",
        "Mild": "#ca8a04",
        "Low": "#16a34a",
    }[result["band"]]
    score = result["score"]
    track = "#dce4f2" if light else "#273249"
    center = "#ffffff" if light else "#080d18"
    st.html(
        f"""
        <div class="risk-ring" style="background:conic-gradient({color} {score}%, {track} 0)">
          <div style="background:{center}"><strong>{score}</strong> / 100</div>
        </div>
        <div style="text-align:center"><strong style="border:1px solid {color};padding:6px 16px;border-radius:18px">{result["band"]} Risk</strong></div>
    """
    )


def show_result(result, fields):
    st.divider()
    st.header(result["headline"])
    launcher("result")
    st.caption(result["kind"] + " · Report " + result["id"] + " · " + result["date"])
    evidence(result["summary"], "blue")
    if result["score"] is not None:
        st.caption(
            "   /   ".join(f"{k} +{v}" for k, v in result["breakdown"].items())
            + f'   /   Model +{result["bonus"]} · capped at 100'
        )
    st.caption(
        "Content risk · "
        + result["content"]
        + " ("
        + str(result["content_points"])
        + " rule points)"
        + "   /   Employer · "
        + result["employer"]["display"]
        + "   /   Extraction · "
        + result["quality"]
    )
    if result["salary"]["conflicts"] or result["checks"]["conflicts"]:
        st.warning("The document contains conflicting details. Review Document analysis below.")
    if result["band"] == "Low":
        st.info("The employer is unverified. Confirm the vacancy independently before proceeding.")
    if result["level"] == INSUFFICIENT:
        st.info("No score assigned. Add the missing details below and scan again.")
    if result["level"] == REVIEW:
        st.warning(
            "The model raised a concern without a major rule match. Check the context before drawing conclusions."
        )
    if any(f["severity"] == "High" for f in result["flags"]):
        st.error("Pause before sending money or sharing private credentials.")
    if result["positives"]:
        st.caption("Reassuring wording detected · see Payment context and waivers below")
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
            st.caption(
                f'Rule points {sum(f["points"] for f in result["flags"])} · ML points {result["bonus"]} · Total capped at 100'
            )
            st.caption(
                "Low 0–20 · Mild 21–40 · Suspicious 41–60 · High 61–80 · Critical 81–100. Points are not probabilities."
            )
        elif result["level"] == INSUFFICIENT:
            st.caption(
                "The classifier may be unreliable for fragments. This result does not verify the offer."
            )
        if result["terms"]:
            with st.expander("What influenced the model?"):
                st.caption(
                    "Largest signed TF-IDF contributions. Positive terms push toward suspicious, negative toward ordinary. Intercept excluded."
                )
                st.dataframe(
                    [{"Term": t, "Contribution": round(v, 5)} for t, v in result["terms"]],
                    hide_index=True,
                )
    if result["score"] is None:
        st.caption("Insufficient evidence for an overall score. Content warnings remain visible.")
    st.subheader("Evidence highlights")
    if not result["flags"]:
        st.info("No configured warnings matched. Verify the role independently.")
    for flag in result["flags"]:
        label = flag["name"] + " · " + flag["impact"]
        if result["score"] is not None:
            label += f' · +{flag["points"]}'
        with st.expander(label, expanded=flag["impact"] in ("Critical", "High")):
            evidence(
                flag["sentence"] or "No matching detail supplied.",
                (
                    "red"
                    if flag["impact"] in ("Critical", "High")
                    else "orange" if flag["points"] else "grey"
                ),
            )
            st.caption(flag["quality"] + (f' · Page {flag["page"]}' if flag["page"] else ""))
            st.text(flag["explanation"])
            st.write(flag["action"])
    if any(p["status"] == "Optional expense" for p in result["payments"]):
        st.info(
            "An expense is described as optional. Confirm that declining it will not affect selection."
        )
    if result["payments"]:
        with st.expander("Payment context and waivers"):
            for item in result["payments"][:30]:
                st.caption(item["status"] + (" · Explicit requirement" if item.get("mandatory") else ""))
                if item["mixed"]:
                    st.caption("This sentence also contains a demand. Review the full warning.")
                    continue
                evidence(
                    item["sentence"],
                    "green" if item["negated"] else "red" if item["status"] == "Demand" else "blue",
                )
                details = [
                    k.title() + " · " + item[k]
                    for k in ("amount", "currency", "purpose", "recipient", "deadline")
                    if item.get(k)
                ]
                if details:
                    st.text("   /   ".join(details))
    employer = result["employer"]
    with st.expander("Employer verification · " + employer["display"]):
        evidence(
            "Offer issuance unverified. Offline comparisons cannot establish who sent a letter.", "grey"
        )
        for label, k in [("Email domain", "domain"), ("Website domain", "website")]:
            if employer.get(k):
                st.text(label + " · " + employer[k])
        for line in employer["issues"] + employer["notes"]:
            st.text(line)
        st.caption(
            "Public registry · " + employer["registry"] + "   /   Recruiter · " + employer["recruiter"]
        )
        st.caption("Indian companies · look up registration independently")
        st.link_button("MCA company records", MCA)
        st.link_button("GST taxpayer search", GST)
    with st.expander("Document analysis · Salary · " + result["salary"]["status"]):
        if result["pay_rows"]:
            st.dataframe(
                [
                    {"Component": k, "Monthly / quoted": m or "—", "Annual": a or "—"}
                    for k, m, a in result["pay_rows"]
                ],
                hide_index=True,
            )
            st.caption(
                "Single amounts without a period may be one-time or annual. Confirm the pay schedule."
            )
        for section in (result["salary"], result["checks"]):
            for kind, tone in (("checks", "green"), ("conflicts", "orange"), ("notes", "blue")):
                for line in section.get(kind, []):
                    evidence(line, tone)
        doc = result["document"]
        for key in ("pages", "created", "modified", "signature"):
            if doc.get(key):
                st.text(key.title() + " · " + str(doc[key]))
        if doc.get("links"):
            st.caption("Embedded destinations · never fetched")
            st.text("\n".join(doc["links"]))
        st.caption("Metadata and visible signatures do not establish authenticity.")
    st.download_button(
        "Download PDF report",
        result["pdf"],
        "JobShield-report.pdf",
        "application/pdf",
        on_click="ignore",
        icon=":material/download:",
    )
    st.caption("Review the redacted report before sharing. Automated masking can miss personal details.")
    st.caption(DISCLAIMER)


def evidence(text, tone):
    st.html(f'<div class="evidence {tone}">{escape(text)}</div>')


def scanner(source, initial="", key="description", document=None):
    fields = {}
    prefix = "" if source == "Text" else key + "_"
    extracted = extract_fields(st.session_state.get(key, initial))
    # Keyed inputs keep their original blank value when text is pasted later.
    # Refresh untouched values before rendering and retain deliberate corrections.
    previous_key, old = st.session_state.get("field_defaults", (None, {}))
    direct = {"title", "company"}
    if source == "Text":
        direct.update(("email", "location", "experience", "employment"))
    for name in LABELS:
        widget = prefix + (name if name in direct else "meta_" + name)
        limit = 160 if name in ("title", "company") else 180
        detected = extracted.get(name, "")[:limit]
        prior = old.get(name, "")[:limit] if previous_key == key else ""
        if widget not in st.session_state or (detected != prior and st.session_state[widget] == prior):
            st.session_state[widget] = detected
    st.session_state.field_defaults = (key, extracted)
    a, b = st.columns(2)
    fields["title"] = a.text_input(
        "Job title",
        key=prefix + "title",
        max_chars=160,
        placeholder="Optional",
    )
    fields["company"] = b.text_input(
        "Company name",
        key=prefix + "company",
        max_chars=160,
        placeholder="Optional",
    )
    if key not in st.session_state:
        st.session_state[key] = initial
    label = "Job description (required)" if source == "Text" else "Extracted text · review and edit"
    if source == "Message":
        label = "Recruitment message or email"
    text = st.text_area(
        label,
        height=210 if source == "Text" else 310,
        key=key,
        max_chars=50000,
        placeholder="Paste a posting or recruitment message…",
    )
    st.caption(f"{len(text):,} / 50,000 characters")
    if source == "Text":
        with st.expander("Optional recruiter and role details"):
            cols = st.columns(2)
            for i, (name, label) in enumerate(
                [
                    ("email", "Recruiter email"),
                    ("salary", "Salary"),
                    ("location", "Job location"),
                    ("experience", "Experience required"),
                    ("employment", "Employment type"),
                ]
            ):
                fields[name] = cols[i % 2].text_input(label, key=name, max_chars=180)
    corrections = {k: v for k, v in fields.items() if k in extracted and v != extracted[k]}
    with st.expander("Review extracted fields · " + str(len(extracted)) + " found"):
        st.caption(
            "Label matches and inferred contacts are estimates. Check the preview before scanning. Corrections change field comparisons. Edit the text to correct quoted evidence."
        )
        cols = st.columns(2)
        for i, (name, label) in enumerate(LABELS.items()):
            if name in fields:
                continue
            original = extracted.get(name, "")[:180]
            value = cols[i % 2].text_input(label, key=prefix + "meta_" + name, max_chars=180)
            if value != original:
                corrections[name] = value
        st.caption(
            "Extraction confidence · "
            + (
                "Lower · check OCR against the original"
                if document and "OCR" in document.get("notice", "")
                else "Higher for direct text · field mapping unverified"
            )
        )
    record = LOCAL and st.checkbox(
        "Save summary locally",
        help="Only score, time, source, warning names and model result are stored.",
    )
    keep_pdf = record and st.checkbox(
        "Also retain a redacted PDF locally",
        help="This can include excerpts and company details. Leave off for summary only.",
    )
    signature = (source, text, fields, corrections, key)
    if "result" in st.session_state and st.session_state.result[0] != signature:
        st.session_state.pop("result")
        forget_chat()
    if st.button("Analyze Job", type="primary", icon=":material/search:"):
        try:
            with st.spinner("Checking the text…"):
                result = predict(text, document=document, corrections=corrections, **fields)
                result["pdf"] = report(result)
                if record:
                    database.save(source, result, result["pdf"] if keep_pdf else None)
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
        st.info(
            "History is disabled. For private local use, start with run_app.bat and opt in when scanning."
        )
        st.stop()
    df = database.history()
    if df.empty:
        st.info("No saved summaries yet. Select Save summary locally when analyzing a job.")
        st.stop()
    a, b = st.columns(2)
    dates = a.date_input(
        "UTC dates",
        (date.fromisoformat(df.scanned_utc.min()[:10]), date.fromisoformat(df.scanned_utc.max()[:10])),
    )
    from src.risk_engine import band

    level = b.selectbox(
        "Risk band", ["All", "Low", "Mild", "Suspicious", "High", "Critical", INSUFFICIENT, REVIEW]
    )
    if len(dates) != 2:
        st.stop()
    result = database.history(*dates)
    result["band"] = [
        band(x) if x is not None and x == x else legacy for x, legacy in zip(result.score, result.level)
    ]
    if level != "All":
        result = result[result.band == level]
    if result.empty:
        st.info("No scans match the filters.")
        st.stop()
    return result
