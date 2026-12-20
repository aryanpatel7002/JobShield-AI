import pymupdf
import pytest
from src.pdf_parser import extract
from src.report_generator import report
from src.predict import predict


@pytest.mark.parametrize("data", [b"", b"invalid", b"%PDF-broken", b"x" * 5242881])
def test_invalid(data):
    with pytest.raises(ValueError):
        extract(data)


def test_pdf_limits():
    with pymupdf.open() as doc:
        doc.new_page()
        with pytest.raises(ValueError):
            extract(doc.tobytes())
        doc[0].insert_text((40, 50), "Pay a registration fee now")
        assert predict(extract(doc.tobytes()))["level"] == "High"
        with pytest.raises(ValueError):
            extract(
                doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="user")
            )
        for _ in range(15):
            doc.new_page()
        with pytest.raises(ValueError):
            extract(doc.tobytes())


def test_report():
    data = report(predict("Send your OTP to abc@gmail.com"), "₹1000 " + "Analyst " * 15, "A & B")
    text = extract(data)
    assert "₹1000" in text and "Critical Risk" in text and "abc@gmail.com" not in text
