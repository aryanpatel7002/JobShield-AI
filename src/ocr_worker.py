"""Bounded OCR child. Only the parent supplies image pixels, parameters and language data."""

import sys
import re
from io import BytesIO

import pymupdf
from PIL import Image, ImageFilter


def recognize(image):
    rgb = image.convert("RGB")
    pix = pymupdf.Pixmap(pymupdf.csRGB, rgb.width, rgb.height, rgb.tobytes(), False)
    pix.set_dpi(220, 220)
    searchable = pix.pdfocr_tobytes(language=sys.argv[1], tessdata=sys.argv[2])
    with pymupdf.open(stream=searchable, filetype="pdf") as doc:
        return doc[0].get_text(sort=True)


def confidence(text):
    return len(
        re.findall(
            r"(?i)\b(?:the|for|and|job|pay|salary|offer|internship|you|dear|company|interview|fee|deposit|send|letter|employment|candidate)\b|नौकरी|रुपये|लिए",
            text,
        )
    )


if __name__ == "__main__":
    image = Image.open(BytesIO(sys.stdin.buffer.read())).convert("L")
    best = recognize(image)
    if not confidence(best):
        clean = image.filter(ImageFilter.MedianFilter(3))
        for angle in (90, 270, 180, 0):
            trial = recognize(clean.rotate(angle, expand=True))
            if confidence(trial) > confidence(best) or (not best.strip() and trial.strip()):
                best = trial
            if confidence(best) >= 2:
                break
    sys.stdout.buffer.write(best.encode("utf8"))
