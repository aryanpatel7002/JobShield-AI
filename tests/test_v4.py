"""Synthetic regression checks, with an optional local PDF supplied by the owner."""

import os
from pathlib import Path
from io import BytesIO
import zipfile

import pymupdf
import pytest
from src import database, pdf_parser
from src.documents import read_upload
from src.document_analyzer import extract_fields, money, salary_analysis
from src.employer_verifier import verify
from src.predict import predict
from src.report_generator import report
from src.risk_engine import indicators


@pytest.mark.parametrize(
    "title", ["Data Analyst", "Backend Developer", "Sales Associate", "UX Designer"]
)
@pytest.mark.parametrize(
    "phrase",
    [
        "We offer you the position of",
        "Selected for the role of",
        "Appointed as",
        "Your designation will be",
        "Employment as",
    ],
)
def test_prose(phrase, title):
    fields = extract_fields(f"{phrase} {title} at Cedar Systems.")
    assert fields["title"] == title
    assert fields["company"] == "Cedar Systems"


@pytest.mark.parametrize(
    "label", ["Ref.", "Ref No.", "Reference Number", "Offer ID", "Letter No.", "Application ID"]
)
@pytest.mark.parametrize("separator", [" ", ": ", " # "])
def test_reference(label, separator):
    assert extract_fields(label + separator + "HR/BLR-447")["reference"] == "HR/BLR-447"


@pytest.mark.parametrize(
    "text,amount",
    [
        ("₹50,000", 50000),
        ("₹6,00,000", 600000),
        ("INR 600000", 600000),
        ("6 LPA", 600000),
        ("6 Lakhs per annum", 600000),
        ("50K per month", 50000),
    ],
)
def test_indian_pay(text, amount):
    assert money(text) == (amount, "INR")


@pytest.mark.parametrize(
    "name",
    [
        "Basic salary",
        "HRA",
        "Special allowance",
        "Gross salary",
        "Net pay",
        "Joining bonus",
        "Employer contribution",
        "Variable compensation",
        "CTC",
    ],
)
@pytest.mark.parametrize("reverse", [True, False])
def test_salary_columns(name, reverse):
    header = "Annual Monthly" if reverse else "Monthly Annual"
    row = "₹1,20,000  ₹10,000" if reverse else "₹10,000  ₹1,20,000"
    result = predict(header + "\n" + name + "  " + row)
    assert any(m == "₹10,000" and a == "₹1,20,000" for _, m, a in result["pay_rows"])


@pytest.mark.parametrize(
    "fee",
    [
        "registration fee",
        "security deposit",
        "training charges",
        "processing fee",
        "interview fee",
        "background verification fee",
        "laptop delivery charge",
        "onboarding fee",
        "refundable deposit",
        "equipment fee",
    ],
)
@pytest.mark.parametrize(
    "prefix,expected",
    [
        ("We never ask for a ", False),
        ("Candidates must pay a ", True),
        ("No application fees, but pay a ", True),
    ],
)
def test_context(prefix, expected, fee):
    assert any(f["key"] == "payment" for f in indicators(prefix + fee + ".")) == expected


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Never pay money for employment.", False),
        ("We provide a free laptop.", False),
        ("Pay ₹2,999 to confirm your appointment.", True),
        ("Candidates must purchase equipment before joining.", True),
        ("Optional training fee for a separate course.", False),
        ("No registration fee is required, but candidates must pay ₹5,000 for training.", True),
        ("Job ke liye paise dene ki zarurat nahi hai.", False),
        ("Registration ke liye 2000 rupaye jama karo.", True),
        ("Company kisi bhi prakar ki fees nahi leti hai.", False),
        ("Selection confirm karne ke liye deposit karna hoga.", True),
        ("नौकरी के लिए कोई शुल्क नहीं लिया जाता है।", False),
        ("नियुक्ति के लिए 3000 रुपये जमा करें।", True),
        ("नौकरी के लिए पैसे भेजना होगा।", True),
        ("Transfer to my personal account before joining.", True),
    ],
)
def test_payment_languages(text, expected):
    r = predict(text)
    assert r["breakdown"]["Financial"] == (65 if expected else 0)


@pytest.mark.parametrize(
    "email",
    ["a@localhost", "test@example.com", "hr@a.invalid", ".a@firm.in", "a..b@firm.in", "hr@bad-.org"],
)
def test_invalid_email(email):
    assert verify("", dict(email=email))["status"] == "Invalid Domain"


def test_payroll():
    assert "credentials" not in {
        f["key"]
        for f in indicators("After joining submit your account number in our secure portal for payroll.")
    }
    assert "credentials" in {
        f["key"] for f in indicators("After joining submit your password for payroll.")
    }


def test_layout():
    with pymupdf.open() as doc:
        page = doc.new_page()
        for x, y, line in [
            (320, 80, "Right side."),
            (40, 80, "Left side."),
            (40, 100, "End left."),
            (320, 100, "End right."),
        ]:
            page.insert_text((x, y), line)
        text, _ = read_upload("offer.pdf", doc.tobytes())
    assert text.index("End left") < text.index("Right side")


def test_head():
    assert (
        extract_fields("C E D A R\nG L O B A L  T E C H\nOffer letter")["company"] == "Cedar Global Tech"
    )


def test_docx_table():
    raw = BytesIO()
    with zipfile.ZipFile(raw, "w") as z:
        z.writestr(
            "word/document.xml",
            "<document><tr>"
            + "".join(
                "<tc><p><t>" + s + "</t></p></tc>" for s in ("Gross salary", "₹50,000", "₹6,00,000")
            )
            + "</tr></document>",
        )
    meta = {}
    text, _ = read_upload(r"..\..\letter.docx", raw.getvalue(), meta)
    assert meta["name"] == "letter.docx"
    assert salary_analysis(extract_fields(text), text)["status"] == "Passed"


def test_review(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "reviews.db")
    scan = database.save("Message", predict("Send your OTP now."))
    database.feedback(scan, "Unsure", "check with HR")
    database.review_feedback(scan, "Excluded")
    assert database.review_queue().iloc[0].note == "check with HR"
    database.feedback(scan, "False negative")
    assert database.review_queue().iloc[0].state == "Pending"
    database.delete(scan)
    assert database.review_queue().empty


def test_timeout(monkeypatch, tmp_path):
    monkeypatch.setattr(pdf_parser, "tessdata", lambda: tmp_path)
    with pytest.raises(ValueError, match="time limit"):
        pdf_parser._ocr(None, deadline=-1)


def test_overlap():
    r = predict("Act now. Keep this secret. Pay ₹900. Pay ₹900.")
    assert r["breakdown"]["Financial"] == 65
    assert r["breakdown"]["Recruitment"] == 30
    assert min(100, sum(r["breakdown"].values()) + r["bonus"]) == r["score"]


def test_local_sample():
    if not os.environ.get("JOBSHIELD_REGRESSION_PDF"):
        pytest.skip("Owner's local regression document not provided")
    path = Path(os.environ["JOBSHIELD_REGRESSION_PDF"])
    meta = {}
    text, _ = read_upload(path.name, path.read_bytes(), meta)
    r = predict(text, document=meta)
    expected = dict(
        company="Nexora Global Tech",
        candidate="Demo Candidate",
        title="Junior Data Scientist",
        reference="NGT/HR/2026/002",
        issued="21 December 2026",
        joining="4 January 2027",
        monthly_gross="₹50,000",
        annual_gross="₹6,00,000",
        mode="Remote",
        probation="Three months",
    )
    assert expected.items() <= r["fields"].items()
    assert r["score"] == 45 and r["content"] == "Low" and not r["breakdown"]["Financial"]
    assert r["employer"]["status"] == "Invalid Domain" and r["employer"]["offer"] == "Unverified"
    assert r["salary"]["status"] == "Passed" and len(r["salary"]["checks"]) == 6
    assert any("disclaimer" in n for n in r["checks"]["notes"])
    assert r["flags"][0]["sentence"] == r["fields"]["email"] and r["flags"][0]["page"] == 1
    assert predict(text + "\n\nPay a mandatory training fee.")["breakdown"]["Financial"] == 65
    with pymupdf.open(stream=report(r), filetype="pdf") as doc:
        content = " ".join(p.get_text() for p in doc)
        assert "₹6,00,000" in content and "Demo Candidate" not in content


def test_registry(tmp_path, monkeypatch):
    from datetime import date

    source = tmp_path / "registry.csv"
    source.write_text(
        "company,domain,cin,gst,source,checked\nCedar Labs,cedar.in,ABC123,,https://www.mca.gov.in/,"
        + date.today().isoformat()
    )
    monkeypatch.setenv("JOBSHIELD_REGISTRY", str(source))
    fields = dict(company="Cedar Labs", email="hr@cedar.in")
    assert verify("", fields)["registry"] == "Partially Verified"
    fields["cin"] = "ABC123"
    result = verify("", fields)
    assert result["registry"] == "Verified" and result["offer"] == "Unverified"
    fields["cin"] = "ABC124"
    assert verify("", fields)["registry"] == "Information Conflict"


def test_new_pages():
    from streamlit.testing.v1 import AppTest
    from src.config import ROOT

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=70).run()
    app.switch_page("pages/8_Scan_Message.py").run()
    app.text_area[0].set_value("Registration ke liye 2000 rupaye jama karo.").run()
    next(b for b in app.button if b.label == "Analyze Job").click().run()
    assert app.session_state["result"][1]["breakdown"]["Financial"] == 65
    app.switch_page("pages/9_Settings.py").run()
    assert not app.exception


@pytest.mark.skipif(not pdf_parser.tessdata(), reason="Requires local English OCR")
def test_sideways_scan():
    from PIL import Image

    with pymupdf.open() as doc:
        page = doc.new_page(width=550, height=250)
        page.insert_text((30, 60), "Internship offer", fontsize=22)
        page.insert_text((30, 110), "Pay a registration fee of INR 900.", fontsize=21)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
        buf = BytesIO()
        Image.frombytes("RGB", (pix.width, pix.height), pix.samples).rotate(90, expand=True).save(
            buf, "PNG"
        )
    text, _ = read_upload("sideways.png", buf.getvalue())
    assert predict(text)["breakdown"]["Financial"] == 65


@pytest.mark.parametrize("failure", [False, True])
def test_doc_cleanup(monkeypatch, failure):
    from src import documents
    from types import SimpleNamespace

    seen = []

    def convert(args, **kwargs):
        path = Path(args[-1])
        assert path.is_file() and path.name == "letter.doc"
        seen.append(path)
        if failure:
            raise OSError()
        return SimpleNamespace(stdout=b"Data engineer offer")

    monkeypatch.setattr(documents.shutil, "which", lambda name: name)
    monkeypatch.setattr(documents.subprocess, "run", convert)
    data = bytes.fromhex("D0CF11E0A1B11AE1")
    if failure:
        with pytest.raises(ValueError):
            read_upload("../job.doc", data)
    else:
        assert read_upload("../job.doc", data)[0] == "Data engineer offer"
    assert seen and not seen[0].parent.exists()


def test_password_masking():
    r = predict("Send your password: TestingSecret42 to HR.")
    with pymupdf.open(stream=report(r), filetype="pdf") as doc:
        assert "TestingSecret42" not in " ".join(p.get_text() for p in doc)
