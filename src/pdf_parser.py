"""In-memory extraction for PDFs and photos. OCR uses local Tesseract data."""

from io import BytesIO
import os, subprocess, sys, time
from src.signature import verify_signatures
from src.layout import positioned_text, normalize
from src.config import OCR_SECONDS, OCR_TOTAL_SECONDS
import re
from pathlib import Path
from threading import Lock

import pymupdf
from PIL import Image, ImageOps

from src.config import ROOT, MAX_UPLOAD_MB

# Serialize native rendering / OCR to limit peak memory on Community Cloud.
_render_lock = Lock()


def check_size(data):
    if not data:
        raise ValueError("This file is empty. Choose another copy.")
    if len(data) > MAX_UPLOAD_MB * 1024**2:
        raise ValueError(f"Choose a file of {MAX_UPLOAD_MB} MB or less.")


def readable(text):
    return (
        sum(c.isalpha() for c in text) >= 3
        and text.count("\ufffd") + text.count("(cid:") <= len(text.strip()) / 40
        and len(set(text.lower().strip())) >= 3
    )


def checked(text):
    text = normalize(text).replace("\x00", "").strip(" \n\r\t")
    if not readable(text):
        raise ValueError(
            "Insufficient readable content. Try a sharper, upright image or paste the text on Scan Job."
        )
    if len(text) > 50000:
        raise ValueError("Paste the relevant sections on Scan Job (50,000 character limit).")
    return text


def tessdata():
    folders = [
        Path(os.environ.get("TESSDATA_PREFIX") or ROOT / "tessdata"),
        ROOT / "tessdata",
        Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
        *Path("/usr/share/tesseract-ocr").glob("*/tessdata"),
        Path("/usr/share/tessdata"),
    ]
    return next((p for p in folders if (p / "eng.traineddata").is_file()), None)


def _ocr(pix, deadline=None):
    path = tessdata()
    if not path:
        raise ValueError(
            "OCR language data is missing. See the README for setup or paste text on Scan Job."
        )
    lang = "eng+hin" if (path / "hin.traineddata").exists() else "eng"
    try:
        timeout = min(OCR_SECONDS, deadline - time.monotonic()) if deadline else OCR_SECONDS
        if timeout <= 0:
            raise subprocess.TimeoutExpired("OCR", timeout)
        run = subprocess.run(
            [sys.executable, "-I", str(ROOT / "src/ocr_worker.py"), lang, str(path)],
            input=pix.tobytes("png"),
            capture_output=True,
            timeout=timeout,
            check=True,
        )
        return run.stdout.decode("utf8")
    except subprocess.TimeoutExpired as exc:
        raise ValueError("OCR time limit reached. Upload fewer pages or paste readable text.") from exc
    except Exception as exc:
        raise ValueError(
            "OCR could not read this page. Try a clearer photo or paste the text on Scan Job."
        ) from exc


def image_text(data, ext):
    check_size(data)
    try:
        with _render_lock, Image.open(BytesIO(data)) as image:
            if image.format != ("PNG" if ext == "png" else "JPEG"):
                raise ValueError(
                    "The image contents do not match the filename. Export a fresh JPG or PNG."
                )
            if image.width * image.height > 32_000_000 or max(image.size) > 12000:
                raise ValueError(
                    "Reduce the image to 32 megapixels or less and at most 12,000 pixels per side."
                )
            image.thumbnail((2500, 2500))
            oriented = ImageOps.exif_transpose(image)
            if "A" in oriented.getbands() or "transparency" in oriented.info:
                rgba = oriented.convert("RGBA")
                oriented = Image.new("RGB", rgba.size, "white")
                oriented.paste(rgba, mask=rgba.getchannel("A"))
            gray = ImageOps.autocontrast(oriented.convert("L"))
            scale = min(2, 2200 / max(gray.size))
            if scale > 1:
                gray = gray.resize(tuple(round(v * scale) for v in gray.size), Image.Resampling.LANCZOS)
            rgb = gray.convert("RGB")
            pix = pymupdf.Pixmap(pymupdf.csRGB, rgb.width, rgb.height, rgb.tobytes(), False)
            pix.set_dpi(220, 220)
            return checked(_ocr(pix))
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Cannot decode this image. Try exporting a JPG or PNG again.") from exc


def read_pdf(data, details=None):
    check_size(data)
    if b"%PDF-" not in data[:1024]:
        raise ValueError("Upload a valid PDF file.")
    pages, scanned, missing = [], [], []
    try:
        with _render_lock, pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass or doc.metadata.get("encryption"):
                raise ValueError("Use an unencrypted copy.")
            if not 1 <= len(doc) <= 15:
                raise ValueError("Use a document with 1 to 15 pages.")
            if details is not None:
                details.update(
                    pages=len(doc),
                    created=doc.metadata.get("creationDate", ""),
                    modified=doc.metadata.get("modDate", ""),
                    links=[],
                    signature="No PDF signature field found. Visual marks not verified.",
                )
            deadline = time.monotonic() + OCR_TOTAL_SECONDS
            for page in doc:
                if details is not None:
                    for widget in page.widgets():
                        if widget.field_type == pymupdf.PDF_WIDGET_TYPE_SIGNATURE:
                            details["signature"] = (
                                "PDF signature field present. Signature and certificate not validated."
                            )
                    for link in page.get_links():
                        if link.get("uri") and len(details["links"]) < 100:
                            details["links"].append(link["uri"][:500])
                text = positioned_text(page, details)
                # Some scanned pages have only a selectable page number or footer.
                if not readable(text) or (len(text.strip()) < 80 and page.get_images()):
                    zoom = min(2.5, 2300 / max(1, page.rect.width, page.rect.height))
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csRGB)
                    if pix.width and pix.height and not pix.is_unicolor:
                        candidate = _ocr(pix, deadline)
                        if readable(candidate) and (
                            not readable(text) or len(candidate.strip()) > len(text.strip())
                        ):
                            text = candidate
                            scanned.append(str(page.number + 1))
                if not readable(text):
                    missing.append(str(page.number + 1))
                pages.append(text)
                if sum(map(len, pages)) > 50000:
                    raise ValueError(
                        "This PDF exceeds 50,000 characters. Paste a shorter section on Scan Job."
                    )
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Cannot read this PDF. Try exporting a new copy.") from exc
    if details is not None and details["signature"].startswith("PDF signature field"):
        details["signature"] = verify_signatures(data, details["signature"])
    notes = []
    if scanned:
        notes.append("OCR used on pages " + ", ".join(scanned) + ".")
    if missing:
        notes.append("No text found on pages " + ", ".join(missing) + ". Check for missing details.")
    if details is not None:
        details.update(ocr=scanned, missing=missing)
    if missing and len(missing) == len(pages):
        raise ValueError("Insufficient readable content. Try a clearer copy.")
    return checked("\n\f\n".join(pages)), " ".join(notes)


def extract(data):
    return read_pdf(data)[0]
