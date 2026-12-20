"""Label-based extraction. A field is a claim, never a verified fact."""

import re
from datetime import datetime
from decimal import Decimal
from src.config import HIGH_MONTHLY_INR

from src.entities import enrich, REF

LABELS = {
    "department": "Department",
    "mode": "Work mode",
    "deadline": "Acceptance deadline",
    "benefits": "Benefits",
    "notice": "Notice period",
    "variable": "Variable pay",
    "contribution": "Employer contribution",
    "company": "Company name",
    "title": "Job title",
    "candidate": "Candidate name",
    "reference": "Reference number",
    "issued": "Issue date",
    "joining": "Joining date",
    "location": "Location",
    "employment": "Employment type",
    "probation": "Probation",
    "hr": "HR name",
    "designation": "HR designation",
    "email": "Contact email",
    "website": "Website",
    "phone": "Contact number",
    "address": "Company address",
    "monthly": "Monthly salary",
    "annual": "Annual salary",
    "monthly_gross": "Monthly gross",
    "annual_gross": "Annual gross",
    "basic": "Basic salary",
    "hra": "HRA",
    "allowance": "Special allowance",
    "bonus": "Bonus",
    "ctc": "CTC",
    "net": "Take-home",
    "experience": "Experience",
    "hours": "Working hours",
    "gst": "GSTIN",
    "cin": "CIN",
}
for key in ("basic", "hra", "allowance", "bonus", "ctc", "net", "variable", "contribution"):
    LABELS["annual_" + key] = "Annual " + LABELS[key]
ALIASES = {
    "bonus": "joining bonus",
    "benefits": "employment benefits",
    "mode": "working mode",
    "company": "employer|company|organization|organisation",
    "title": "position|role|designation|job role",
    "candidate": "candidate|employee name|to",
    "reference": REF,
    "issued": "date|offer date|date of issue",
    "joining": "start date|date of joining",
    "location": "work location|job location",
    "probation": "probation period",
    "hr": "hr|recruiter name",
    "phone": "phone|mobile|telephone",
    "address": "address|registered office",
    "email": "email|e-mail|official email",
    "website": "careers page|url",
    "monthly_gross": "monthly gross salary|gross monthly salary|gross salary",
    "annual_gross": "annual gross salary|yearly gross salary",
    "annual": "yearly salary",
    "basic": "basic|monthly basic",
    "allowance": "allowances?|special allowances",
    "ctc": "annual ctc|cost to company",
    "net": "net salary|take home salary",
    "hours": "work hours|hours",
    "experience": "experience required",
}
EMAIL = r"[\w.+-]{1,80}@[\w.-]{1,254}"
WEB = r"(?:https?://|www\.)[^\s<>]+"
FIELDS = {
    k: re.compile(
        r"(?im)^[ \t]*(?:"
        + label
        + "|"
        + ALIASES.get(k, label)
        + r")[ \t]*(?:[:#–-]| {2,}|\t|\n)[ \t]*([^\n\f]{1,180})"
    )
    for k, label in LABELS.items()
}


def extract_fields(text: str) -> dict:
    values = {}
    for key, regex in FIELDS.items():
        hit = regex.search(text)
        if hit:
            values[key] = hit[1].strip()
    for k, pattern in {
        "email": EMAIL,
        "website": WEB,
        "candidate": r"(?im)^dear +([^,\n]{2,65})[,]",
        "phone": r"(?:\+91[- ]?)?[6-9]\d{9}\b",
        "gst": r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\wZ\w\b",
        "company": r"(?im)^([a-z][\w &.]{1,60}(?:pvt\.? ltd\.?|limited|llp))$",
    }.items():
        if k not in values and (m := re.search(pattern, text)):
            values[k] = (m[1] if m.groups() else m[0]).rstrip(".,")
    return enrich(text, values)


def parse_date(value):
    for fmt in ("%d %B %Y", "%d %b %Y", "%d %m %Y", "%Y %m %d", "%B %d %Y"):
        try:
            return datetime.strptime(re.sub(r"[, /.-]+", " ", value.strip()), fmt)
        except ValueError:
            pass


def check_document(text: str, fields: dict) -> dict:
    conflicts, notes = [], []
    first, start = (parse_date(fields.get(k, "")) for k in ["issued", "joining"])
    deadline = parse_date(fields.get("deadline", ""))
    if deadline and first and deadline < first:
        conflicts.append("Acceptance deadline precedes the offer date.")
    if first and start and start < first:
        conflicts.append("Joining precedes the offer date.")
    if re.search(r"(?i)\b(?:full[- ]time only|exclusively full[- ]time)\b", text) and re.search(
        r"(?i)\bpart[- ]time only\b", text
    ):
        conflicts.append("Conflicting full-time and part-time requirements.")
    for key in ("company", "reference", "employment", "joining", "monthly", "annual"):
        if len({v.strip().casefold() for v in FIELDS[key].findall(text)}) > 1:
            conflicts.append("Multiple values for " + LABELS[key].lower() + ".")
    if not fields.get("reference"):
        notes.append("Reference number unavailable.")
    if re.search(
        r"(?i)\b(?:fictional|synthetic|sample (?:only|offer|letter)|for (?:software )?testing only|test data)\b",
        text,
    ):
        notes.append("Possible demonstration disclaimer. Excluded as a risk signal.")
    if re.search(r"(?i)\b(?:signature|signed by|digitally signed)\b", text):
        notes.append("Signature wording present. A visual mark cannot authenticate the signer.")
    return dict(conflicts=conflicts, notes=notes)


def money(value):
    match = re.fullmatch(
        r"(?i)\s*(₹|rs\.?|inr|usd|\$)?\s*([\d,]+(?:\.\d+)?)\s*(lpa|lakhs?|k)?\s*(?:/-|per month|per annum|annually)?\s*",
        value,
    )
    if match and re.fullmatch(r"\d+(?:,\d+)*(?:\.\d+)?", match[2]) and len(match[2]) < 24:
        unit = (
            "USD" if (match[1] or "").lower() in ("$", "usd") else "INR" if match[1] or match[3] else ""
        )
        return (
            Decimal(match[2].replace(",", ""))
            * (1000 if (match[3] or "").lower() == "k" else 100000 if match[3] else 1),
            unit,
        )


def salary_analysis(fields: dict, text: str) -> dict:
    checks, errors, notes = [], [], []
    amounts = {k: money(fields.get(k, "")) for k in LABELS}
    for keys, factor, label in [
        *(
            (("annual_" + key, key), 12, "Annual vs monthly " + LABELS[key])
            for key in ("basic", "hra", "allowance")
        ),
        (
            ("annual_gross", "annual_basic", "annual_hra", "annual_allowance"),
            1,
            "Annual gross vs components",
        ),
        (("annual", "monthly"), 12, "Annual salary vs 12 monthly payments"),
        (("annual_gross", "monthly_gross"), 12, "Annual vs monthly gross"),
        (
            ("monthly_gross", "basic", "hra", "allowance"),
            1,
            "Monthly gross vs listed basic, HRA and allowance",
        ),
    ]:
        if all(amounts[k] for k in keys):
            values = [amounts[k] for k in keys]
            if len({u for _, u in values if u}) > 1:
                notes.append("Currencies differ. Check the pay terms.")
                continue
            expected = sum(x for x, _ in values[1:]) * factor
            (checks if abs(expected - values[0][0]) <= 1 else errors).append(label)
    if any(fields.get(k) for k in ("ctc", "net", "bonus")):
        notes.append("CTC, take-home and bonuses are separate from recurring gross pay.")
    for k in ("monthly", "monthly_gross", "annual", "annual_gross"):
        value = amounts[k]
        if value and value[1] == "INR" and value[0] >= HIGH_MONTHLY_INR * (12 if "annual" in k else 1):
            if re.search(
                r"(?i)no experience|fresher|guaranteed selection|[12] hours? (?:daily|per day)",
                text + " " + fields.get("experience", "") + " " + fields.get("hours", ""),
            ):
                notes.append(
                    "High pay with limited work or entry requirements. Confirm the hours and compensation independently."
                )
                break
    return dict(
        status="Check figures" if errors else "Passed" if checks else "Insufficient comparable figures",
        checks=checks,
        conflicts=errors,
        notes=notes,
    )
