import html
import re
import unicodedata

from src.config import FIELDS


def clean(text):
    """Keep negations, email addresses, punctuation and currency for rule checks."""
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKC", html.unescape(text)).casefold()
    text = re.sub(r"<[^<>]{1,500}>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def combine(row):
    return " ".join(clean(row.get(field)) for field in FIELDS).strip()


def model_text(text):
    # Remove unique addresses and normalize amounts to reduce memorization.
    text = re.sub(r"[\w.+-]+@[\w.-]+", " emailaddress ", clean(text))
    return re.sub(r"(?:₹|\brs\.?|\binr|\$)\s*[\d,]+", " amount ", text)
