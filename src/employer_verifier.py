"""Offline consistency checks only. No URLs from a document are fetched."""

import re
from difflib import SequenceMatcher
from urllib.parse import urlsplit
from src.registry import compare
from src.document_analyzer import EMAIL, WEB

FREE = {"gmail.com", "outlook.com", "hotmail.com", "yahoo.com", "yahoo.in", "rediffmail.com"}
DISPOSABLE = {"mailinator.com", "yopmail.com", "guerrillamail.com", "tempmail.com", "10minutemail.com"}
SHORT = {"bit.ly", "tinyurl.com", "t.me", "cutt.ly", "shorturl.at", "is.gd"}
MCA = "https://www.mca.gov.in/"
GST = "https://services.gst.gov.in/services/searchtp"


def host(url):
    try:
        return (
            (urlsplit(url if "://" in url else "//" + url).hostname or "").lower().removeprefix("www.")
        )
    except ValueError:
        return ""


def valid(domain):
    return bool(
        len(domain) <= 253
        and re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domain)
        and not re.search(r"(?:^|\.)example\.(?:com|org|net)$", domain)
        and domain.split(".")[-1] not in {"invalid", "test", "local", "example", "localhost"}
    )


def verify(text: str, fields: dict, links=()) -> dict:
    email = fields.get("email", "").strip()
    domain = email.rpartition("@")[2].lower()
    website = host(fields.get("website", ""))
    company = fields.get("company", "")
    notes, issues, suspect = [], [], []
    invalid = (
        email
        and (
            not re.fullmatch(EMAIL, email)
            or ".." in email
            or email.startswith(".")
            or ".@" in email
            or not valid(domain)
        )
    ) or (fields.get("website") and not valid(website))
    addresses = {
        re.sub(r"\W+", "", v.casefold())
        for v in re.findall(r"(?im)^registered office\s*:[ \t]*([^\n]{4,180})", text)
    }
    if len(addresses) > 1:
        issues.append("Registered office addresses differ. Confirm the latest filing.")
    if invalid:
        issues.append("Invalid or reserved email or website domain.")
    if domain in FREE:
        notes.append("Free mailbox. Confirm the recruiter independently.")
    if domain in DISPOSABLE:
        issues.append("Disposable email provider.")
    if (
        website
        and domain
        and domain not in FREE
        and not (domain == website or domain.endswith("." + website) or website.endswith("." + domain))
    ):
        issues.append("Email and website domains differ. An agency or separate portal may explain this.")
    brand = re.sub(
        r"[^a-z0-9]", "", re.sub(r"\b(?:private|pvt|ltd|limited|llp|inc|corp)\b", "", company.lower())
    )
    for d in set([domain, website]) - {""} - FREE:
        stem = d.split(".")[0]
        if (
            len(brand) >= 4
            and brand != stem
            and (
                SequenceMatcher(None, brand, stem).ratio() >= 0.78
                or stem.translate(str.maketrans("01", "ol")) == brand
            )
        ):
            issues.append("Possible lookalike spelling in " + d + ".")
        elif len(brand) >= 4 and brand not in stem and stem not in brand:
            notes.append("Company spelling differs from " + d + ". Compare with an independent listing.")
    for url in [*re.findall(WEB, text), *links]:
        d = host(url.rstrip(".,)"))
        if (
            d in SHORT
            or "xn--" in d
            or "@" in url.split("://")[-1].split("/")[0]
            or re.fullmatch(r"[\d.]+", d)
        ):
            suspect.append(url)
    for k, label in (
        ("address", "Company address"),
        ("hr", "HR name"),
        ("phone", "Phone"),
        ("cin", "CIN"),
        ("gst", "GSTIN"),
    ):
        notes.append(label + (" supplied, unconfirmed." if fields.get(k) else " unavailable."))
    if re.search(r"(?i)(?:careers|jobs)[./]", text):
        notes.append("Careers link supplied. Find the employer site independently.")
    registry, observations = compare(fields, domain, website)
    notes.extend(observations)
    if registry == "Information Conflict":
        issues.append("Registration identifier differs from the local record.")
    status = (
        "Invalid Domain"
        if invalid
        else (
            "Inconsistent Information"
            if issues
            else "Unverified" if company or domain or website else "Verification Unavailable"
        )
    )
    return dict(
        status=status,
        registry=registry,
        recruiter="Unverified",
        notes=notes,
        issues=issues,
        links=list(dict.fromkeys(suspect)),
        domain=domain,
        website=website,
        offer="Unverified",
    )
