"""Synthetic cases for the offer-review upgrade. Do not train on these."""

from io import BytesIO
import json
import sqlite3

import pymupdf
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest
from src import database
from src.config import ROOT
from src.documents import read_upload
from src.document_analyzer import extract_fields, salary_analysis
from src.employer_verifier import verify
from src.predict import predict
from src.report_generator import report
from src.pdf_parser import extract
from src.risk_engine import indicators, band

CASES = json.loads((ROOT / "data/samples/payment_context.json").read_text(encoding="utf-8-sig"))
OFFER = """Company: Nexora Global Tech
Job Title: Junior Data Scientist
Annual Salary: ₹6,00,000
Monthly Salary: ₹50,000
Selection: Technical assessment and interviews
Working Days: Monday to Friday
Probation: Three months

We do not charge recruitment fees or require a security
deposit."""


@pytest.mark.parametrize(
    "expected,text", [(name == "demand", s) for name, rows in CASES.items() for s in rows]
)
def test_payments(expected, text):
    flags = indicators(text, "Campus Ltd")
    assert any(f["key"] == "payment" for f in flags) == expected


def make_pdf(demand=False):
    with pymupdf.open() as doc:
        doc.new_page().insert_text((40, 60), OFFER.replace("₹", "INR "))
        if demand:
            doc.new_page().insert_text((40, 60), "Pay INR 2000 for registration by Friday.")
        return doc.tobytes()


@pytest.mark.parametrize("pdf", [False, True])
def test_acceptance(pdf):
    text = extract(make_pdf()) if pdf else OFFER
    result = predict(text)
    assert not any(f["key"] == "payment" for f in result["flags"])
    assert result["content_points"] == 0 and result["content"] == "Low"
    assert result["fields"]["company"] == "Nexora Global Tech"
    assert result["fields"]["title"] == "Junior Data Scientist"
    assert result["salary"]["status"] == "Passed"
    assert result["employer"]["status"] == "Unverified"
    assert result["positives"]
    assert predict(text + "\n\nA registration fee is mandatory.")["level"] == "High"


def test_pdf_evidence():
    doc = {}
    text, _ = read_upload("offer.pdf", make_pdf(True), doc)
    result = predict(text, document=doc)
    flag = next(f for f in result["flags"] if f["key"] == "payment")
    assert flag["points"] == 65 and flag["page"] == 2
    assert "Pay INR 2000" in flag["sentence"]
    pdf = extract(report(result))
    assert "Page 2" in pdf and "Pay INR 2000" in pdf and result["id"] in pdf


def test_secondary_fields():
    result = predict("You must transfer USD 100 to the agent by Friday.")
    item = result["payments"][0]
    assert item["currency"] == "USD" and item["mandatory"] and item["deadline"] == "by friday"
    assert item["recipient"] == "the agent" and not item["negated"]


def test_salary():
    fields = extract_fields(
        "Basic salary: ₹25,000\nHRA: ₹10,000\nSpecial allowance: ₹15,000\nMonthly gross salary: ₹50,000\nAnnual gross salary: ₹6,00,000\nCTC: ₹8,00,000\nTake-home: ₹42,000"
    )
    assert len(salary_analysis(fields, "")["checks"]) == 2
    fields["annual_gross"] = "₹700000"
    assert salary_analysis(fields, "")["conflicts"]
    assert salary_analysis({"ctc": "600000", "monthly": "20000"}, "")["status"] != "Passed"


@pytest.mark.parametrize(
    "email,website,status",
    [
        ("hr@example.invalid", "", "Invalid Domain"),
        ("hr@bad..org", "", "Invalid Domain"),
        ("hr@host.org", "https://another.org", "Inconsistent Information"),
        ("hr@host.org", "https://host.org", "Unverified"),
        ("hr@mailinator.com", "", "Inconsistent Information"),
        ("", "", "Verification Unavailable"),
    ],
)
def test_employer(email, website, status):
    assert verify("", dict(email=email, website=website))["status"] == status


@pytest.mark.parametrize(
    "score,value",
    [
        (0, "Low"),
        (20, "Low"),
        (21, "Mild"),
        (40, "Mild"),
        (41, "Suspicious"),
        (60, "Suspicious"),
        (61, "High"),
        (80, "High"),
        (81, "Critical"),
        (100, "Critical"),
    ],
)
def test_band(score, value):
    assert band(score) == value


def test_privacy(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "demo.db")
    result = predict(
        "Candidate name: Anita Sharma\n\nAnita Sharma, send your OTP 876543 to user@bank.org."
    )
    pdf = report(result)
    text = extract(pdf)
    for secret in ("Anita Sharma", "876543", "user@bank.org"):
        assert secret not in text
    scan = database.save("PDF", result)
    assert database.saved_pdf(scan) is None
    saved = database.save("PDF", result, pdf)
    database.feedback(saved, "False positive")
    assert database.saved_pdf(saved) == pdf
    database.delete(saved)
    with sqlite3.connect(database.DB) as db:
        assert not db.execute("SELECT * FROM feedback").fetchall()
        assert not db.execute("SELECT * FROM reports").fetchall()


def test_timing():
    assert "documents" in {
        x["key"] for x in indicators("Send your Aadhaar on WhatsApp before interview.")
    }
    assert "documents" not in {
        x["key"] for x in indicators("After joining, upload your PAN card to the HR portal.")
    }
    assert "urgency" not in {x["key"] for x in indicators("Please confirm acceptance by Friday.")}


def test_txt():
    assert "deposit" in read_upload("offer.txt", OFFER.encode())[0]
    for invalid in (b"PK\x03\x04hello", b"hello\x00", b"%PDF-hello", b"\xffabc", b"!!!"):
        with pytest.raises(ValueError):
            read_upload("offer.txt", invalid)


def test_ui_pdf(monkeypatch):
    upload = BytesIO(make_pdf(True))
    upload.name = "letter.pdf"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    app.switch_page("pages/2_Upload_PDF.py").run()
    app.button[0].click().run()
    assert not app.exception and app.session_state["result"][1]["content"] == "High"
    assert app.get("download_button")


def test_partial_unreadable():
    with pymupdf.open() as doc:
        doc.new_page().insert_text((40, 60), "Pay an interview fee today.")
        doc.new_page()
        details = {}
        text, _ = read_upload("partial.pdf", doc.tobytes(), details)
    result = predict(text, document=details)
    assert result["headline"] == "Insufficient Evidence" and result["score"] is None
    assert result["flags"][0]["key"] == "payment"


def test_dates_links_and_disclaimers():
    text = "SYNTHETIC\nIssue date: 25 December 2026\nJoining date: 15 December 2026\nVisit https://bit.ly/abc"
    result = predict(text)
    assert result["checks"]["conflicts"] and result["employer"]["links"]
    assert any("disclaimer" in s for s in result["checks"]["notes"])
    assert not any(x["key"] == "payment" for x in result["flags"])


def test_mixed_context_and_informational_pay():
    assert not indicators("Your base pay INR 50,000 per month. We cover the training fees.", "Example")
    assert (
        indicators("We do not require a deposit but you must transfer USD 250 by tomorrow.", "Example")[
            0
        ]["key"]
        == "payment"
    )
    assert (
        indicators("We do not charge a fee. Transfer USD 200 to a third party.", "Example")[0]["key"]
        == "payment"
    )
    assert not indicators("Never pay anyone for a job.", "Example")


def test_hindi_report():
    result = predict("₹५०० जमा करें।")
    assert result["level"] == "High"
    assert report(result).startswith(b"%PDF")


def test_conditional_and_mixed():
    result = predict("If you do not pay INR 500, your selection will be cancelled.")
    assert result["content_points"] >= 65
    result = predict("There is no registration fee but pay ₹999 to join.")
    assert result["level"] == "High" and not result["positives"]


def test_repeated_payment_and_corrections():
    result = predict(
        OFFER + "\n\nPay INR 200 for registration. Pay INR 200 for registration.",
        corrections={"annual": "₹500000"},
    )
    assert len([f for f in result["flags"] if f["key"] == "payment"]) == 1
    assert result["salary"]["status"] == "Check figures"


def test_live_paste_and_salary_override():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    app.switch_page("pages/1_Scan_Job.py").run()
    app.text_area[0].set_value(OFFER).run()
    assert app.text_input(key="company").value == "Nexora Global Tech"
    assert app.text_input(key="meta_monthly").value == "₹50,000"
    app.button[2].click().run()
    result = app.session_state["result"][1]
    assert result["employer"]["status"] == "Unverified"
    assert result["salary"]["status"] == "Passed"
    app.text_input(key="meta_monthly").set_value("₹40,000").run()
    app.text_area[0].set_value(OFFER + " More details.").run()
    app.button[2].click().run()
    assert app.session_state["result"][1]["salary"]["status"] == "Check figures"
    app.button[1].click().run()
    assert not app.text_input(key="meta_monthly").value and not app.exception
