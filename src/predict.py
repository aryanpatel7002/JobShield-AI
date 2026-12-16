import hashlib
import io
import json
from functools import lru_cache
from datetime import datetime, timezone

import joblib
import sklearn

from src.config import ROOT, MODEL, METRICS
from src.preprocessing import clean, combine
from src.risk_engine import assess, indicators
from src.explain import contributions
from src.guidance import guide


@lru_cache(maxsize=1)
def load_model():
    try:
        trusted = json.loads((ROOT / "src/trusted.json").read_text())
        binary, metadata = MODEL.read_bytes(), METRICS.read_bytes()
        for file, data in [(MODEL, binary), (METRICS, metadata)]:
            if hashlib.sha256(data).hexdigest() != trusted[file.name]:
                return None
        metrics = json.loads(metadata)
        if metrics["sklearn"] == sklearn.__version__:
            return joblib.load(io.BytesIO(binary)), metrics
    except (OSError, ValueError, KeyError, ImportError, EOFError):
        pass
    return None


def predict(description, **fields):
    if not any(c.isalpha() for c in clean(description)) or len(description) > 50000:
        raise ValueError("Enter the offer text using up to 50,000 characters.")
    text = combine(dict(fields, description=description))
    context = " . ".join([description] + list(fields.values()))
    flags = indicators(context, fields.get("company", ""))
    loaded = load_model()
    label, version, terms = "Rules only", "Rules v2", []
    suspicious = False
    if loaded:
        pipe, info = loaded
        if hasattr(pipe, "decision_function"):
            value = pipe.decision_function([text])[0]
        else:
            value = pipe.predict_proba([text])[0, 1]
        suspicious = bool(value >= info["threshold"])
        label = "Suspicious pattern" if suspicious else "Ordinary pattern"
        version = info["model"] + " / " + info["trained"][:10] + " / Rules v2"
        terms = contributions(pipe, text)
        if not terms:
            suspicious = False
            label = "No recognized model terms"
    result = dict(assess(flags, suspicious), ml=label, version=version, terms=terms,
                date=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    return guide(result, description, fields)

