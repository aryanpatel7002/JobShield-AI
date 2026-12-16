"""Synthetic applicant scenarios. These are behavioral checks, never training rows."""
import json
import pytest
from src.config import ROOT, MODEL
from src.predict import predict
from src.guidance import REVIEW, INSUFFICIENT
from src.report_generator import report
from src.pdf_parser import extract

CASES = json.loads((ROOT / "data/samples/india_offers.json").read_text(encoding="utf-8-sig"))


CASES += json.loads((ROOT / "data/samples/india_followup.json").read_text(encoding="utf-8-sig"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_offer(case):
    result = predict(case["description"], title=case["title"], company=case["company"])
    expected = case["expected"].split("|")
    if not MODEL.exists() and case["name"] == "Payroll duties":
        expected = ["Low"]
    assert result["level"] in expected, result
    assert result["actions"] and result["headline"]
    if result["level"] in (REVIEW, INSUFFICIENT):
        assert result["score"] is None
    if result["level"] == "High":
        assert any(f["severity"] != "Low" for f in result["flags"])


def test_unscored_report():
    result = predict("Interested in working with us?")
    assert "job title" in result["missing"]
    text = extract(report(result))
    assert "Insufficient information" in text and "/100" not in text
    assert "employer name" in text and "responsibilities" in text


def test_offer_letter_pipeline():
    import pymupdf
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_textbox((40, 40, 450, 500), CASES[2]["description"])
        result = predict(extract(pdf.tobytes()))
    assert result["level"] == "High"
    assert "Pause payment" in extract(report(result))
