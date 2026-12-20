import hashlib
import io
import re
from uuid import uuid4
from src.config import RULE_VERSION
from src.entities import classify, PAY_LABELS, PAY_KEYS, ANNUAL_KEYS
from src.risk_engine import grouped, finding, PAYMENT, band
from src.payment_detector import payment_findings, sentences
from src.document_analyzer import extract_fields, salary_analysis, check_document
from src.employer_verifier import verify
from src.pdf_parser import readable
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


def predict(description, *, document=None, corrections=None, **fields):
    if not isinstance(description, str) or len(description) > 50000:
        raise ValueError("Enter the offer text using up to 50,000 characters.")
    if not readable(clean(description)):
        raise ValueError("Insufficient readable content. Check the extracted text.")
    document = document or {}
    found = extract_fields(description)
    fields = {**found, **{k: v for k, v in fields.items() if v}, **(corrections or {})}
    model_input = re.sub(
        r"(?im)^[ \t]*(?:sample|fake|real|test data|synthetic|for testing only)(?: offer letter| job posting)?[ .!\t]*$",
        "",
        description,
    )
    model_input = re.sub(
        r"(?im)^[ \t]*(?:fictional company|sample only|for (?:software )?testing only|test data)(?:[ /]+(?:sample only|not a valid employment offer))?[ .!\t]*$",
        "",
        model_input,
    )
    text = combine(dict(fields, description=model_input))
    extra = [
        v
        for k, v in fields.items()
        if v
        and v not in description
        and k in ("title", "company", "email", "salary", "employment", "experience", "location")
    ]
    context = "\n\n".join([description] + extra)
    payments = payment_findings(context, PAYMENT)
    flags = indicators(context, fields.get("company", ""), payments)

    employer = verify(description, fields, document.get("links", []))
    salary = salary_analysis(fields, description)
    checks = check_document(description, fields)
    dates = [re.match(r"(?:D:)?(\d{14})", document.get(k, "") or "") for k in ("created", "modified")]
    if all(dates) and dates[0][1] > dates[1][1]:
        checks["notes"].append(
            "PDF modification appears earlier than creation. Check device clocks and time zones."
        )
    if "Multiple values for company name." in checks["conflicts"]:
        employer["issues"].append("Different company names appear in labelled fields.")
        if employer["status"] != "Invalid Domain":
            employer["status"] = "Inconsistent Information"

    def add(key, name, why, action, needles):
        page, sentence = next(
            (
                (i, s)
                for i, s, _ in sentences(description)
                if any(n and n.lower() in s.lower() for n in needles)
            ),
            (None, ""),
        )
        if (
            key == "identity"
            and fields.get("email")
            and fields["email"] in sentence
            and employer["domain"]
        ):
            sentence = fields["email"]
        item = finding(key, name, why, action, sentence, page)
        item["quality"] = "Cross-check"
        flags.append(item)

    if employer["issues"]:
        add(
            "identity",
            "Employer details conflict",
            " ".join(employer["issues"]),
            "Check the official domain and registration independently.",
            (
                [fields.get("email")]
                if fields.get("email")
                and fields["email"] in description
                and any("domain" in issue or "email" in issue for issue in employer["issues"])
                else [fields.get("website"), "Company:", "Registered office:", "GSTIN", "CIN"]
            ),
        )
    if employer["links"]:
        add(
            "links",
            "Unclear link destination",
            "A link uses a shortener, an IP, user information or an encoded domain.",
            "Find the official site independently. Avoid following the link.",
            employer["links"],
        )
    conflicts = salary["conflicts"] + [c for c in checks["conflicts"] if "company name" not in c]
    if conflicts:
        add(
            "terms",
            "Conflicting terms",
            " · ".join(conflicts),
            "Request corrected terms in writing.",
            ["salary", "gross", "joining", "deadline", "start date", "reference", "employment type"],
        )
    employer["display"] = (
        "Information Conflict"
        if employer["status"] == "Inconsistent Information"
        else employer["status"]
    )
    grouped(flags)
    breakdown = dict.fromkeys(["Recruitment", "Financial", "Employer", "Document", "Privacy"], 0)
    groups = {
        "payment": "Financial",
        "identity": "Employer",
        "email": "Employer",
        "terms": "Document",
        "credentials": "Privacy",
        "documents": "Privacy",
    }
    for item in flags:
        breakdown[groups.get(item["key"], "Recruitment")] += item["points"]
    content_points = min(
        100,
        sum(breakdown.values())
        - breakdown["Document"]
        - sum(f["points"] for f in flags if f["key"] == "identity"),
    )
    for item in flags + payments:
        if not document.get("pages") or item.get("sentence") not in description:
            item["page"] = None
        if item.get("page") and str(item["page"]) in document.get("ocr", []):
            item["quality"] = "OCR · confirm against original"
    quality = (
        "Partial"
        if document.get("missing")
        else (
            "OCR · review"
            if document.get("ocr") or "OCR" in document.get("notice", "")
            else "Readable text" if document else "User input"
        )
    )
    loaded = load_model()
    label, version, terms = "Rules only", RULE_VERSION, []
    suspicious = False
    if loaded:
        pipe, info = loaded
        if hasattr(pipe, "decision_function"):
            value = pipe.decision_function([text])[0]
        else:
            value = pipe.predict_proba([text])[0, 1]
        suspicious = bool(value >= info["threshold"])
        label = "Suspicious pattern" if suspicious else "Ordinary pattern"
        version = info["model"] + " / " + info["trained"][:10] + " / " + RULE_VERSION
        terms = contributions(pipe, text)
        if not terms:
            suspicious = False
            label = "No recognized model terms"
    result = dict(
        assess(flags, suspicious),
        ml=label,
        version=version,
        terms=terms,
        date=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )
    guide(result, description, fields)
    result.update(
        id=uuid4().hex[:12].upper(),
        document=document,
        quality=quality,
        kind=classify(description),
        breakdown=breakdown,
        pay_rows=[
            (
                k.title(),
                fields.get(PAY_KEYS.get(k, k), ""),
                fields.get(ANNUAL_KEYS.get(k, "annual_" + k), ""),
            )
            for k in PAY_LABELS
            if fields.get(PAY_KEYS.get(k, k)) or fields.get(ANNUAL_KEYS.get(k, "annual_" + k))
        ],
        fields=fields,
        employer=employer,
        salary=salary,
        checks=checks,
        payments=payments,
        content=band(content_points),
        content_points=content_points,
        positives=list(
            dict.fromkeys(p["sentence"] for p in payments if p["negated"] and not p["mixed"])
        ),
    )
    if not result["flags"] and not result["missing"] and result["score"] == 0:
        result["checks"]["notes"].append(
            "Role, duties and contact details were found. Their authenticity is unconfirmed."
        )
    if document.get("missing"):
        result.update(score=None, level="Insufficient information", headline="Insufficient Evidence")
        result["actions"].insert(
            0, "Some pages were unreadable. Review any warnings and obtain a complete copy."
        )
    elif result["score"] is not None and result["score"] >= 21 and result["level"] == "Low":
        result["headline"] = "Check these warning signs before proceeding"
    result["band"] = band(result["score"]) if result["score"] is not None else result["level"]
    if result["score"] is not None and result["band"] in ("High", "Critical"):
        result["headline"] = "Pause and verify this offer independently"
    reasons = [f"{k} +{v}" for k, v in breakdown.items() if v]
    if result["bonus"]:
        reasons.append(f'Model +{result["bonus"]}')
    result["summary"] = " · ".join(reasons) or "No scored indicators"
    if result["score"] is None:
        result["summary"] = "Overall score withheld. Review the available evidence."
    elif reasons and label == "Ordinary pattern":
        result["summary"] += ". The model matches ordinary wording. Specific warnings still count."
    if any(p["negated"] for p in payments) and not breakdown["Financial"]:
        result["summary"] += " Fee waiver or warning detected. Payment contributes 0 points."
    if any(p["status"] == "Optional expense" for p in payments):
        result["actions"].insert(
            0, "Confirm that declining optional expenses will not affect selection."
        )
    return result
