"""Synthetic fixtures only. No real applicants' files in the test suite."""
from io import BytesIO
from zipfile import ZipFile
import tomllib

import pymupdf
import pytest
from streamlit.testing.v1 import AppTest

from src.config import MAX_UPLOAD_MB, ROOT
from src.documents import read_upload
from src.pdf_parser import tessdata
from src.predict import predict

NEEDS_OCR = pytest.mark.skipif(not tessdata(), reason="Run python -m src.setup_ocr for OCR tests")


def make_docx():
    out = BytesIO()
    xml = b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Data analyst internship</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Pay a registration </w:t></w:r><w:r><w:t>fee of INR 900.</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>'
    with ZipFile(out, "w") as archive:
        archive.writestr("word/document.xml", xml)
        archive.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    return out.getvalue()


def sample_image(fmt):
    with pymupdf.open() as doc:
        page = doc.new_page(width=550, height=250)
        page.insert_text((30, 60), "Virtual Internship Offer", fontsize=24)
        page.insert_text((30, 110), "Pay a registration fee of INR 900.", fontsize=20)
        page.insert_text((30, 150), "Confirm your application today.", fontsize=20)
        return page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes(fmt)


def test_limit_consistency():
    with (ROOT / ".streamlit/config.toml").open("rb") as config:
        assert tomllib.load(config)["server"]["maxUploadSize"] == MAX_UPLOAD_MB == 20
    with pytest.raises(ValueError, match="20 MB"):
        read_upload("oversize.pdf", b"x" * (20 * 1024**2 + 1))
    with pymupdf.open() as doc:
        doc.new_page().insert_text((40, 80), "Synthetic offer for data engineer")
        doc.embfile_add("padding.bin", b"x" * (6 * 1024**2))
        data = doc.tobytes(expand=255)
        assert len(data) > 5 * 1024**2
        assert "data engineer" in read_upload("job.pdf", data)[0]


@pytest.mark.parametrize("name", ["bad.exe", "wrong.doc", "blank.docx", "wrong.jpg", "wrong.png"])
def test_invalid_format(name):
    with pytest.raises(ValueError):
        read_upload(name, b"broken file")


def test_word():
    text, _ = read_upload("offer.DOCX", make_docx())
    assert "Pay a registration fee" in text
    assert predict(text)["level"] == "High"


@NEEDS_OCR
@pytest.mark.parametrize("extension", ["jpg", "jpeg", "png"])
def test_photo(extension):
    text, note = read_upload("photo." + extension, sample_image("png" if extension == "png" else "jpeg"))
    assert "OCR" in note and "registration fee" in text.lower()
    assert predict(text)["level"] == "High"


@NEEDS_OCR
def test_mixed_pdf():
    with pymupdf.open() as doc:
        doc.new_page().insert_text((35, 60), "Ordinary selectable first page")
        page = doc.new_page(width=550, height=250)
        page.insert_image(page.rect, stream=sample_image("jpeg"))
        text, note = read_upload("mixed.pdf", doc.tobytes())
    assert "selectable" in text and "registration fee" in text.lower()
    assert "pages 2" in note


def test_unpaid_internship():
    result = predict("We offer an internship in Statistics with Example Labs. "
                     "This program is designed to provide training. You will not receive salary or benefits. "
                     "Maintain strict confidentiality. Example Labs, First Floor, North Building, Delhi.")
    assert result["missing"][0] == "specific responsibilities"
    assert result["score"] is None
    assert any("unpaid" in a for a in result["actions"])


def test_word_preview_edit(monkeypatch):
    import streamlit as st
    upload = BytesIO(make_docx())
    upload.name = "synthetic.docx"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: upload)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page("pages/2_Upload_PDF.py").run()
    assert "registration fee" in app.text_area[0].value
    app.text_area[0].set_value("We have a role available.").run()
    app.button[0].click().run()
    assert not app.exception and app.session_state["result"][1]["score"] is None
