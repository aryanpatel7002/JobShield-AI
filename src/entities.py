"""Extract candidate and employer claims from prose, letterhead and pay tables."""

import re
from src.layout import normalize, unspace

DATE = r"(?:\d{1,2}[ ./-](?:[A-Za-z]{3,9}|\d{1,2})[ ./-]\d{4}|\d{4}-\d\d-\d\d|[A-Za-z]+ \d{1,2},? \d{4})"
REF = r"(?:ref(?:erence)?(?:[ .]*(?:no|number|id))?|offer id|letter no|application id)\.?"
AMT = r"(?:₹|INR|Rs\.?|USD|\$)?[ \t]*\d[\d,]*(?:\.\d+)?(?: *(?:LPA|lakhs?|K)\b)?"
PAY_LABELS = {
    "basic": "basic(?: salary| pay)?",
    "hra": "hra|house rent allowance",
    "allowance": "special allowances?|allowances?",
    "gross": "(?:total )?gross(?: pay| salary)?",
    "net": "net(?: salary| pay)?|take.home",
    "ctc": "ctc|cost to company",
    "variable": "variable (?:pay|compensation)",
    "contribution": "employer contributions?",
    "bonus": "(?:joining )?bonus",
    "salary": "salary",
}
PAY_KEYS = {"gross": "monthly_gross", "salary": "monthly"}
ANNUAL_KEYS = {"gross": "annual_gross", "salary": "annual"}


def classify(text: str) -> str:
    for kind, pattern in (
        (
            "Offer letter",
            r"offer (?:of employment|letter|you)|appointment letter|appointed as|joining date",
        ),
        ("Recruitment email", r"(?m)^(?:from|subject|to):"),
        ("Recruitment message", r"whatsapp|telegram|reply now|message me|dm me|paise|rupaye|नौकरी|भर्ती"),
    ):
        if re.search(pattern, text, re.I):
            return kind
    return "Job description" if len(text.split()) >= 30 else "Recruitment message"


def salary_rows(text: str):
    annual_first = False
    for raw in text.splitlines():
        line = raw.strip()
        if re.search(r"monthly", line, re.I) and re.search(r"annual", line, re.I):
            annual_first = line.lower().index("annual") < line.lower().index("monthly")
        for key, label in PAY_LABELS.items():
            m = re.fullmatch(rf"(?i)(?:{label})[ \t:|–-]+({AMT})[ \t|]+({AMT})[ \t|]*", line)
            if m:
                a, b = (v.strip() for v in m.groups())
                yield key, (b, a) if annual_first else (a, b)
                break


def enrich(text: str, values: dict) -> dict:
    lines = [line.strip() for line in normalize(text).splitlines() if line.strip()]
    prose = re.sub(r"\s+", " ", text)

    def capture(key, pattern, source=prose, flags=re.I):
        if not values.get(key) and (m := re.search(pattern, source, flags)):
            values[key] = m[1].strip(" ,.-")

    if values.get("candidate", "").lower() in ("candidate", "applicant", "sir", "madam", "sir/madam"):
        values.pop("candidate")
    capture("candidate", r"(?im)^accepted by[ :]+([^\n\f]{2,70})$", text)
    capture("candidate", rf"(?m)^([A-Z][a-zA-Z'-]+(?: [A-Z][a-zA-Z'-]+){{1,3}})  +{DATE}$", text, 0)
    capture(
        "company",
        r"(?m)^(?:For|On behalf of) +([A-Z][\w.&'-]*(?: +[A-Z][\w.&'-]*){0,6})[ \t]*$",
        text,
        0,
    )
    capture(
        "company",
        r"(?:position|role|employment|internship|job|offer) (?:at|with|from) ([A-Z][\w&.-]*(?: [A-Z][\w&.-]*){1,5})",
        prose,
        0,
    )
    # The tracked second line can be adjacent to an untracked uppercase brand.
    head = [
        unspace(x)
        for x in lines[:5]
        if re.fullmatch("[A-Z &.-]{3,65}", x)
        and x not in ("HUMAN RESOURCES", "OFFER LETTER", "OFFER OF EMPLOYMENT", "EMPLOYMENT OFFER")
    ]
    if (
        "company" not in values
        and len(head) >= 2
        and (any(" " in h for h in head) or any(unspace(x) != x for x in lines[:5]))
    ):
        values["company"] = " ".join(head[:2]).title()
    capture(
        "title",
        r"(?:\b(?:position|role|post) of |appointed as |designation will be |employment as |selected as )(?:an? |the )?([^,;.!?\n]{2,80}?)(?=,|\.|;| at | with | starting | effective | from | in the | on \d|$)",
    )
    if values.get("title") and not values.get("company"):
        capture(
            "company",
            re.escape(values["title"]) + r" (?:at|with) ([A-Z][\w&-]*(?: [A-Z][\w&-]*){0,5})",
            prose,
            0,
        )
    capture("reference", rf"\b{REF}[ \t:#-]+([A-Za-z0-9][A-Za-z0-9_.\-/]{{2,65}})", text)
    capture("issued", rf"(?m)(?:^|  )({DATE})[ \t]*$", text)
    capture(
        "joining",
        rf"(?:starting|commencing|join(?:ing)?|start date|effective)(?: (?:on|from|is|will be))?[: ]+({DATE})",
    )
    capture("deadline", rf"(?:accept|return|respond|confirm)[^.!?]{{0,65}}?\bby ({DATE})")
    capture("employment", r"\b(full[- ]time|part[- ]time|fixed[- ]term|internship|contractual)\b")
    capture("department", r"\b(?:with|join|in) the ([\w &]{2,40}?) (?:team|department)\b")
    capture("mode", r"\b(remote(?:ly)?|hybrid|on[- ]site|work from home|in.office)\b")
    if values.get("mode", "").lower() in ("remotely", "remote", "work from home"):
        values["mode"] = "Remote"
    capture(
        "hr",
        r"(?m)^(?!For )([A-Z][a-zA-Z'-]+(?: [A-Z][a-zA-Z'-]+){1,3})\n(?:HR|Human Resources|Talent Acquisition) (?:Manager|Director|Executive|Lead)\b",
        text,
        0,
    )
    capture(
        "designation",
        r"(?im)^((?:human resources|hr|talent acquisition) (?:manager|director|head|lead|executive))$",
        text,
    )
    capture(
        "probation",
        r"\b((?:one|two|three|four|five|six|nine|twelve|\d+)[ -](?:months?|days?|weeks?)) probation\b",
    )
    if values.get("probation"):
        values["probation"] = re.sub(
            r"(?i)^(\w+)[ -](month|day|week)$",
            lambda m: m[1].capitalize() + " " + m[2] + ("s" if m[1].lower() not in ("one", "1") else ""),
            values["probation"],
        )
    capture(
        "hours",
        r"(\d{1,2}(?::\d\d)? *(?:am|pm)? (?:to|–|-) \d{1,2}(?::\d\d)? *(?:am|pm)(?: IST)?|\d+ hours? (?:a|per) day)",
    )
    capture("benefits", r"(?:eligible for|benefits include) ([^.!?]{3,140})")
    capture("notice", r"(\d+[- ](?:days?|months?)) notice")
    for k, (monthly, annual) in salary_rows(text):
        values[PAY_KEYS.get(k, k)] = monthly
        values[ANNUAL_KEYS.get(k, "annual_" + k)] = annual
    if not re.search(r"(?i)\b(?:ctc|gross|net|basic|bonus)\b", prose):
        capture(
            "annual", rf"\b(?:salary|pay|compensation)(?: is| of)?[: ]+({AMT} *(?:per annum|annually))"
        )
        capture("annual", r"\b(\d+(?:\.\d+)? *(?:LPA|lakhs? per annum))\b")
        capture("monthly", rf"({AMT}) *(?:per month|/month)\b")
    return values
