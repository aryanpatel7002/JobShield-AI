"""Optional one-time setup for local machines without system OCR language packs."""
from hashlib import sha256
from urllib.request import urlopen

from src.config import ROOT

DIGESTS = {
    "eng": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
    "hin": "4c73ffc59d497c186b19d1e90f5d721d678ea6b2e277b719bee4e2af12271825",
}


def install():
    folder = ROOT / "tessdata"
    folder.mkdir(exist_ok=True)
    for code, digest in DIGESTS.items():
        target = folder / f"{code}.traineddata"
        if target.exists() and sha256(target.read_bytes()).hexdigest() == digest:
            continue
        url = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/" + target.name
        with urlopen(url, timeout=90) as response:
            data = response.read(8 * 1024**2)
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Could not verify {target.name}. Install the Tesseract language data manually.")
        target.write_bytes(data)
    print("English and Hindi OCR data are ready.")


if __name__ == "__main__":
    install()
