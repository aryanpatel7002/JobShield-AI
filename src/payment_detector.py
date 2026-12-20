"""Local clause analysis. Preserve original spans separately from normalized matches."""

import re
from src.preprocessing import clean

AMOUNT = r"(?:(?:₹|rs\.?|inr|\$|usd)\s*\d[\d,]*(?:\.\d+)?|\d[\d,]*\s*(?:rupees|rupaye|rupay|rs|रुपये|रुपए|rupye|rupe))"
EXTRA = [
    r"(?:send|transfer|pay|deposit|remit) (?:to |into )?(?:my|our|a|the) personal (?:bank )?(?:account|upi)",
    r"(?:paisa|paise|rupaye|fees?|deposit) (?:den[ae]|bhejn[ae]|jama|bharn[ae]) (?:hoga|hogi|karo|krdo|kar do|padega|padegi)",
    r"(?:पैसे|रुपए|रुपये|फीस|शुल्क) (?:जमा करो|देना होगा|भेजना होगा|देनी होगी)",
    r"(?:recruitment|medical(?: examination)?|background verification|laptop delivery|training|equipment|agency)[ -](?:fees?|charges?|deposit|payment)",
    r"(?:must|need to|have to|required to|please|kindly) (?:buy|purchase) (?:your |a |the )?(?:laptop|equipment|kit|uniform)",
    r"(?:send|transfer|make|remit) (?:the |a )?payment (?:to|via|by)",
    r"(?:pay|send|transfer|deposit) (?:the |a )?(?:amount|funds|money|deposit) to",
    r"(?:deposit|payment|fees?|paise) (?:karna|dena|bharna|jama karna) (?:hoga|padega|hai)",
    r"(?:सुरक्षा जमा|शुल्क जमा|फीस जमा) (?:करना|करें|करना होगा)",
    r"(?:pay|submit) (?:a |the )?(?:refundable )?deposit",
]
DENY = re.compile(
    r"\b(?:no|not|never|without|don['’]t|doesn['’]t|won['’]t|neither|avoid|mat)\b(?! (?:interview(?! fee)|experience|delay|later|only|miss|forget|wait|hesitate|refundable|optional)\b)"
)
WARNING = re.compile(
    r"beware|fraudsters may|reported that scammers|warning example|fraud alert|scam(?:mer)?s? (?:may|will|often|ask)|example of (?:fraud|scam)|reported (?:a |an )?(?:message|scam)|ignore (?:any )?messages|do not fall for"
)
SPLIT = re.compile(
    r"(?<!\bRs\.)(?<!\bDr\.)(?<!\bMr\.)(?<=[.!?।])\s+|\n[ \t]*\n|(?<=\n)(?=[A-Za-z][A-Za-z ]{1,32}:)",
    re.I,
)
BREAK = re.compile(
    r";|\b(?:but|however|except|instead|lekin|magar|although|yet|whereas|nevertheless)\b|,\s*(?=(?:please |kindly |you |candidates |applicants )*(?:pay|send|transfer|deposit|must|shall|remit|share|make)\b)|\b(?:and|or)\s+(?=(?:you |candidates |applicants )?(?:must|shall|have to|need to|please|kindly)\b)|लेकिन|परंतु",
    re.I,
)


def sentences(text: str):
    for number, page in enumerate(text.split("\f"), 1):
        for raw in SPLIT.split(page):
            if raw.strip():
                yield number, raw.strip(), clean(raw).replace("’", "'")


def context(clause: str, start: int, end: int) -> str:
    left, right = clause[:start].strip()[-220:], clause[end:].strip()[:100]
    if (
        re.search(
            r"(?:your|our|their|annual|monthly|gross|fixed|base|basic|starting|total|net|take.home) (?:base )?$",
            left + " ",
        )
        and clause[start:].startswith("pay ")
        and not re.search(r"\b(?:to secure|for (?:registration|training|joining|verification))\b", right)
    ):
        return "Compensation"
    if re.search(r"\b(?:free of cost|no charges applicable)\b", right) and not re.search(
        r"\b(?:must pay|pay now)\b", clause
    ):
        return "Waived or denied"
    if re.search(r"\bif (?:you|candidates?) (?:do not|don't|fail to)$", left) and re.search(
        r"\b(?:lose|cancel\w*|reject\w*|forfeit|withdraw\w*)\b", right
    ):
        return "Demand"
    if re.search(r"\b(?:optional|voluntary)\b", clause) and not re.search(
        r"not optional|must|mandatory|required|to (?:confirm|secure)|or lose", clause
    ):
        return "Optional expense"
    if WARNING.search(left):
        return "Reported warning"
    if re.match(
        r"(?:is |are |will be )?(?:not (?:required|needed|charged|payable|applicable)|waived|free of cost|nahi|nahin|mat|नहीं|न लें|न भेजें|prohibited)",
        right,
    ):
        return "Waived or denied"
    if re.search(r"कोई|नहीं|बिना", left) and "नहीं" in clause:
        return "Waived or denied"
    denial = list(DENY.finditer(left))
    if denial:
        tail = left[denial[-1].end() :]
        # A fresh obligation ends the scope. Coordinated objects share the denial.
        if not re.search(
            r"\b(?:must|shall|then|now|please|kindly|have to|need to|mandatory|compulsory)\b", tail
        ):
            if not (
                re.search(r"\b(?:fees?|charges?|deposit|payment)\b", tail)
                and re.search(r"\b(?:and|or|,)\s*(?:you )?$", tail.strip())
                and re.match(r"pay|send|transfer", clause[start:])
                and denial[-1].group() == "no"
            ):
                return "Waived or denied"
    actor = r"\b(?:we|company|employer|organisation|organization|firm)(?: will| shall)?"
    covered = (
        actor
        + r" (?:pay|cover|covers|pays|bear|bears|reimburse|reimburses|waive|waives)(?: for)?(?: (?:all|your|the|any|laptop|equipment|medical)){0,5}$"
    )
    if re.search(covered, left) or (
        re.search(actor + r"$", left) and re.match(r"(?:pay|transfer|send|deposit)\b", clause[start:])
    ):
        return "Employer expense"
    if re.match(
        r"(?:is |are )?(?:paid|borne|covered|reimbursed) by (?:us|the employer|the company)|refunds?|policy|reimbursements?",
        right,
    ):
        return "Informational"
    if re.search(
        r"\b(?:salary|monthly|annual|gross|basic|ctc|stipend|bonus|reimbursement|compensation)[: -]*$",
        left,
    ) or re.match(
        r"(?:as (?:a |your )?(?:salary|bonus|joining bonus|reimbursement|stipend)|monthly|annually|per (?:month|annum|year|week)|ctc|salary|stipend)\b",
        right,
    ):
        if not re.search(r"\b(?:you|candidate|must|please|kindly|applicant)\b", left):
            return "Compensation"
    return "Demand"


def payment_findings(text: str, pattern: re.Pattern) -> list:
    records = []
    for page, original, normalized in sentences(text):
        for clause in BREAK.split(normalized):
            clause = clause.strip()
            hits = list(pattern.finditer(clause))
            if not hits:
                if re.search(r"(?:provide|supply|receive) (?:a )?free (?:laptop|equipment)", clause):
                    records.append(
                        dict(sentence=original, page=page, status="Employer benefit", negated=False)
                    )
                if re.search(
                    r"never pay|no charges applicable|free of cost|fees? (?:nahi|nhi|nahin)|paise dene ki zarurat (?:nahi|nhi|nahin)|शुल्क नहीं",
                    clause,
                ):
                    records.append(
                        dict(sentence=original, page=page, status="Waived or denied", negated=True)
                    )
                continue
            for hit in hits:
                status = context(clause, *hit.span())
                if status == "Demand" and re.search(
                    r"(?:nahi|nahin|nhi|नहीं) (?:hai|hoga|leti|lagegi|देनी|लेती|है)", clause[hit.end() :]
                ):
                    status = "Waived or denied"

                def field(regex):
                    found = re.search(regex, clause)
                    return found[1].strip() if found else ""

                if (
                    records
                    and records[-1]["sentence"] == original
                    and records[-1]["status"] == status
                    and records[-1]["page"] == page
                ):
                    continue
                amounts = list(re.finditer(AMOUNT, clause))
                nearest = min(amounts, key=lambda m: abs(m.start() - hit.start()), default=None)
                amount = nearest.group() if nearest else ""
                currency = ("USD" if re.search(r"usd|\$", amount) else "INR") if amount else ""
                purpose = field(
                    r"(?:for |towards )((?:the )?[a-z ]{2,40}?)(?= by | via | to |[.,]|$)"
                ) or field(
                    r"((?:registration|recruitment|medical examination|processing|application|security|training|verification|onboarding|equipment|interview|laptop delivery) (?:fee|charge|deposit|payment)s?)\b"
                )
                if not purpose:
                    purpose = field(
                        r"((?:document verification|registration|training|onboarding|equipment|laptop delivery|processing|security deposit|interview|medical examination|background verification))\b"
                    )
                recipient = field(
                    r"\bto ((?:the )?[\w@.-]+(?: [\w@.-]+){0,2}?)(?= via | by | before | for |[.,]|$)"
                )
                if recipient.startswith(
                    ("secure", "confirm", "book", "join", "unlock", "reserve", "activate", "release")
                ):
                    recipient = ""
                deadline = field(r"\b((?:by|before|within) [\w: -]{1,28}|today|tomorrow|immediately)")
                required = bool(
                    re.search(
                        r"\b(?:must|mandatory|required|compulsory|have to|hoga|padega)\b|होगा", clause
                    )
                )
                records.append(
                    dict(
                        sentence=original,
                        page=page,
                        status=status,
                        phrase=hit.group(),
                        amount=amount,
                        currency=currency,
                        purpose=purpose,
                        recipient=recipient,
                        deadline=deadline,
                        mandatory=required and status == "Demand",
                        negated=status == "Waived or denied",
                    )
                )
                if status == "Demand":
                    break
    # A waiver followed by a demand must never highlight the full sentence green.
    mixed = {(p["page"], p["sentence"]) for p in records if p["status"] == "Demand"}
    for record in records:
        record["mixed"] = record["negated"] and (record["page"], record["sentence"]) in mixed
    return records
