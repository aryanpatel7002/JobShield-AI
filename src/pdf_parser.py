import pymupdf


def extract(data):
    if len(data) > 5 * 1024**2:
        raise ValueError("Choose a PDF of 5 MB or less.")
    if b"%PDF-" not in data[:1024]:
        raise ValueError("Upload a valid PDF file.")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass or doc.metadata.get("encryption"):
                raise ValueError("Use an unencrypted copy.")
            if not 1 <= len(doc) <= 15:
                raise ValueError("Use a document with 1 to 15 pages.")
            # Text extraction only. Never follow links or run actions.
            text = "\n".join(page.get_text(sort=True) for page in doc)
    except (RuntimeError, pymupdf.FileDataError) as exc:
        raise ValueError("Cannot read this PDF. Try exporting a new copy.") from exc
    if not text.strip():
        raise ValueError("No selectable text. Image-only scans need OCR first.")
    if len(text) > 50000:
        raise ValueError("Paste the relevant sections on Scan Job (50,000 character limit).")
    return text
