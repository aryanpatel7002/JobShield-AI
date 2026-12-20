"""Optional private, operator-reviewed source records. Never follow document links."""

import csv
import os
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


def compare(fields: dict, domain: str, website: str) -> tuple[str, list[str]]:
    source = os.getenv("JOBSHIELD_REGISTRY")
    unavailable = ("Verification Unavailable", [])
    if not source:
        return unavailable

    def key(value):
        return " ".join(value.casefold().split())

    try:
        with Path(source).open(encoding="utf-8-sig", newline="") as file:
            matches = []
            for row in csv.DictReader(file):
                if not row["company"].strip() or key(row["company"]) != key(fields.get("company", "")):
                    continue
                if not 0 <= (date.today() - date.fromisoformat(row["checked"])).days <= 90:
                    continue
                url = urlsplit(row["source"])
                if url.scheme != "https" or url.hostname not in {
                    "www.mca.gov.in",
                    "mca.gov.in",
                    "services.gst.gov.in",
                    "www.gst.gov.in",
                }:
                    continue
                if row["cin"].strip() or row["gst"].strip():
                    matches.append(row)
        if len(matches) != 1:
            return unavailable
        row = matches[0]
        notes = [
            "Local registry snapshot checked " + row["checked"] + ". Only employer records are compared."
        ]
        compared = [
            key(fields[k]) == key(row[k]) for k in ("cin", "gst") if fields.get(k) and row[k].strip()
        ]
        if False in compared:
            return "Information Conflict", notes + [
                "Registration identifier differs from the local record."
            ]
        for k in ("address", "hr"):
            if fields.get(k) and row.get(k):
                notes.append(
                    k.title()
                    + (" matches" if key(fields[k]) == key(row[k]) else " differs from")
                    + " the supplied directory entry. Confirm independently."
                )
        if row.get("careers") and website:
            notes.append(
                "Careers host "
                + ("matches" if website == urlsplit(row["careers"]).hostname else "differs from")
                + " the reviewed listing."
            )
        if compared and domain and domain == key(row["domain"]):
            return "Verified", notes
        return "Partially Verified", notes
    except (OSError, csv.Error, KeyError, ValueError, AttributeError):
        return unavailable
