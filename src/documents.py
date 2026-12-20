"""Extract visible document text without opening Word or running embedded code."""

from io import BytesIO
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from defusedxml import ElementTree

from src.pdf_parser import checked, check_size, image_text, read_pdf

FORMATS = ["jpg", "jpeg", "png", "pdf", "docx", "doc", "txt"]


def _docx(data):
    try:
        with ZipFile(BytesIO(data)) as archive:
            parts = archive.infolist()
            if len(parts) > 2000 or sum(p.file_size for p in parts) > 100 * 1024**2:
                raise ValueError(
                    "This Word file expands beyond the processing limit. Export it as a PDF."
                )
            if "word/document.xml" not in archive.namelist():
                raise ValueError("Choose a valid Word document.")
            selected = [
                p
                for p in parts
                if re.fullmatch(r"word/(?:document|header\d*|footer\d*)\.xml", p.filename)
            ]
            if sum(p.file_size for p in selected) > 8 * 1024**2:
                raise ValueError("This Word document is too complex. Export a shorter PDF.")
            lines = []
            for part in sorted(
                selected,
                key=lambda part: (
                    0 if "header" in part.filename else 2 if "footer" in part.filename else 1
                ),
            ):
                tree = ElementTree.fromstring(archive.read(part), forbid_dtd=True)
                rows = {p: row for row in tree.iterfind(".//{*}tr") for p in row.iterfind(".//{*}p")}
                previous = None
                for paragraph in tree.iterfind(".//{*}p"):
                    runs = []
                    for node in paragraph.iter():
                        tag = node.tag.rsplit("}", 1)[-1]
                        if tag in ("br", "cr", "tab"):
                            runs.append("\t" if tag == "tab" else "\n")
                        elif tag == "t":
                            runs.append(node.text or "")
                    row = rows.get(paragraph)
                    if row is not None and row is previous:
                        lines[-1] += "  " + "".join(runs)
                    else:
                        lines.append("".join(runs))
                    previous = row
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
            "Cannot open this DOCX. Save an unencrypted Word copy or export a PDF."
        ) from exc
    return checked("\n".join(lines))


def _legacy(data):
    if not data.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        raise ValueError("Invalid Word 97–2003 file. Save it as DOCX or PDF.")
    tool = shutil.which("antiword")
    if not tool:
        raise ValueError("This host lacks Antiword. Save your DOC as DOCX or PDF.")
    try:
        # Some Windows Antiword builds read stdin in text mode, corrupting OLE bytes.
        # Use a private, short-lived file with a fixed name, never the supplied path.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "letter.doc"
            path.write_bytes(data)
            output = subprocess.run(
                [tool, "-m", "UTF-8.txt", "-w", "0", str(path)],
                capture_output=True,
                timeout=12,
                check=True,
            )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Cannot read this DOC. Save an unlocked copy as DOCX or PDF.") from exc
    return checked(output.stdout.decode("utf-8", errors="replace"))


def read_upload(name, data, details=None):
    check_size(data)
    name = re.split(r"[\\/]", name)[-1]
    if details is not None:
        details["name"] = re.sub(r"[^\w. ()-]", "_", name).lstrip(". ")[:120]
    ext = Path(name).suffix.lower().lstrip(".")
    if ext not in FORMATS:
        raise ValueError("Choose a JPG, JPEG, PNG, PDF, DOC, DOCX or TXT file.")
    if ext == "txt":
        if len(data) > 200004 or data.startswith((b"%PDF-", b"PK\x03\x04", b"MZ")):
            raise ValueError("Choose a UTF-8 text file of up to 50,000 characters.")
        try:
            raw = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Save as UTF-8 plain text.") from exc
        if any(ord(c) < 32 and c not in "\n\t\r" for c in raw):
            raise ValueError("Invalid plain text file.")
        return checked(raw.replace("\r\n", "\n")), ""
    if ext == "pdf":
        return read_pdf(data, details)
    if ext in ("doc", "docx"):
        return (
            _legacy(data) if ext == "doc" else _docx(data)
        ), "Word text only. Export as PDF to include scanned pages."
    return image_text(data, ext), "OCR used. Check amounts, names and dates against the photo."
