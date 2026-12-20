"""Context-sensitive recruitment checks. Count each evidence type once."""

import re

from src.config import MEDIUM, HIGH, ML_POINTS, WEIGHTS
from src.preprocessing import clean

from src.payment_detector import AMOUNT, EXTRA, WARNING, payment_findings, sentences
from src.config import RISK_BANDS

FEE = (
    r"(?:registration|application|processing|training|joining|upfront|refundable|interview|"
    r"placement|onboarding|verification|equipment|certificate|certification|courier|delivery|"
    r"dispatch|shipping|laptop|uniform|id card|activation|background check|documentation|kit|"
    r"security|booking|service|enrolment|enrollment|exam|admission|workstation)"
)
PAY = "|".join(
    [
        *EXTRA,
        rf"(?:add|load|put|credit|top up|fund) (?:a minimum of |at least |another )?{AMOUNT} (?:to|into|in|on) (?:your |the |our )?(?:wallet|balance|task account|account)",
        rf"(?:unlock|release|withdraw) (?:your )?(?:earnings|commission|funds|payout)[^.!?;]{{0,28}}(?:recharge|deposit|pay) {AMOUNT}",
        rf"{FEE}[- ](?:fees?|charges?|payment|deposit|costs?|amount)",
        rf"(?:refundable|mandatory|complete|pay for) (?:a )?(?:[a-z-]+ ){{0,3}}(?:verification|booking|onboarding|activation|reservation|token|amount|deposit)(?: of| worth| for|:)?\s*{AMOUNT}",
        rf"(?:pay|remit|send|transfer|deposit|submit|bharo|bhejo|भेजें|जमा करें) (?:us |a |an |only |just |of |the |advance |refundable |token |sum of ){{0,3}}(?:upfront|in advance|{AMOUNT}|deposit|fees?|cash|money|funds)",
        rf"{AMOUNT}\s*(?:(?:via |by |through |ka |ki |upi |se |pe |kar |payment ){{0,4}}(?:jama|bhej|bhejo|bharo|pay|deposit|transfer|करें|जमा करें|भेजें)|(?:is )?(?:refundable|required|compulsory|mandatory|payable))",
        rf"{AMOUNT} (?:for|towards|to (?:book|secure|reserve|unlock|activate)) (?:your |a |the )?{FEE}",
        r"(?:paise|paisa|fees?|payment|rupaye) (?:bhej do|bhejo|bharo|karo|karna|jama)",
        r"(?:pay|send|transfer|scan)\b[^.!?;]{0,24}(?:upi|qr code|crypto)",
        r"(?:pay|make|send|transfer|complete) (?:the |a |an )?(?:refundable |small )?(?:advance|token|initial|upfront) payment",
        r"(?:refundable|security|advance) deposit|upfront payment|payment (?:is )?required|gift cards?|(?:recharge|top up) (?:your |the )?(?:wallet|account)",
        r"(?:पंजीकरण|रजिस्ट्रेशन|ट्रेनिंग|वेरिफिकेशन|सुरक्षा) (?:फीस|शुल्क|राशि)|(?:पैसे|रुपये) (?:भेजें|भेजो|जमा करें)",
    ]
)
SECRET = r"(?:otp|cvv|password|net banking login|upi pin|bank details|bank credentials|account number|pin|one.time password|ओटीपी|पिन)"
TASK = (
    r"(?:(?:rating|rate|review|liking|like|subscribe to|reviewing) (?:our |these |youtube |amazon |online |the )?"
    r"(?:products?|videos?|channels?|hotels?|restaurants?|apps?|listings?)|"
    r"(?:google(?: maps)?|five[- ]star|5[- ]star|product|hotel) (?:reviews?|ratings?)|"
    r"(?:paid|simple|online|prepaid|whatsapp|telegram|daily) tasks?|"
    r"(?:paid|commission|earnings) per task|(?:task|review) (?:karo|karna)|"
    r"(?:रेटिंग|रिव्यू) (?:दें|करें))"
)
RULES = {
    "payment": (
        "Payment request",
        f"(?:{PAY})",
        "A transfer or fee may be a condition of recruitment.",
        "Pause payment. Confirm the charge with HR using a number from the employer’s own website.",
    ),
    "credentials": (
        "Sensitive credentials",
        rf"(?:(?:send|share|provide|submit|enter|tell|give|need|require|forward|disclose)\b[^.!?;]{{0,42}}?\b{SECRET}|{SECRET} (?:aur otp )?(?:bhejo|batao|required|share karo|भेजें|बताएं|शेयर करें))",
        "The wording asks for sensitive account information.",
        "Keep PINs, passwords and OTPs private. Confirm the onboarding process independently.",
    ),
    "tasks": (
        "Paid online tasks",
        TASK,
        "The offer links simple online tasks or ratings to pay or a chat channel.",
        "Check the contract and payout terms. Do not fund a wallet to unlock tasks or withdraw earnings.",
    ),
    "guarantee": (
        "Guaranteed selection",
        r"(?:guaranteed (?:job|selection|position|placement|income)|(?:selection|job) (?:is )?guaranteed|100% (?:selection|job)|(?:job|placement|naukri) pakk[ai]|नौकरी पक्की)",
        "The outcome appears promised in advance.",
        "Request written selection criteria and confirm the vacancy.",
    ),
    "interview": (
        "Interview bypass",
        r"(?:no interviews?|without (?:an? |any )?interviews?|direct selection|bina interview)",
        "Normal screening may be skipped.",
        "Ask who will assess your application and when.",
    ),
    "income": (
        "Unusual earnings promise",
        rf"(?:earn (?:lakhs|thousands) (?:daily|weekly)|(?:earn|make|get)\s+(?:up to )?{AMOUNT}\s*(?:daily|a day|per day|/day)|easy money|instant income|(?:roz|daily) {AMOUNT} (?:kamao|kamaye))",
        "A short-term earnings claim needs context.",
        "Request a pay breakdown, hours and written duties.",
    ),
    "urgency": (
        "Time pressure",
        r"(?:join (?:immediately|today) or|limited slots|act now|today only|last chance|within \d+ minutes|pay immediately|reply immediately)",
        "A deadline can rush a decision.",
        "Take time to verify the offer before responding.",
    ),
    "email": (
        "Personal email",
        r"[\w.+-]{1,80}@(?:gmail|yahoo|hotmail|outlook|rediffmail)\.(?:com|in|co\.in)",
        "A free mailbox alone proves little.",
        "Cross-check the recruiter with the employer’s published email address.",
    ),
    "channel": (
        "Chat platform",
        r"(?:whatsapp|telegram)",
        "A chat account alone cannot establish identity.",
        "Confirm the recruiter outside the chat through the employer’s website.",
    ),
    "pressure": (
        "Coercive pressure",
        r"(?:do not (?:tell|contact) (?:anyone|your family|hr|the company)|keep (?:this|the offer) secret|(?:offer|application|selection) (?:will be |is )?(?:immediately )?cancelled (?:immediately|unless|if)|pay now or lose)",
        "Pressure or isolation can block independent checks.",
        "Pause and consult a trusted contact or placement cell.",
    ),
    "documents": (
        "Early identity request",
        r"(?:(?:share|send|submit|upload).{0,42}(?:aadhaar|aadhar|pan card|passport).{0,50}(?:whatsapp|telegram|before (?:the )?(?:interview|selection))|before (?:the )?(?:interview|selection).{0,50}(?:aadhaar|pan card|passport))",
        "Identity documents are requested early or by chat.",
        "Verify the purpose and use an authenticated onboarding portal.",
    ),
    "agent": (
        "Recruitment intermediary",
        r"(?:third.party|external|independent|unverified) (?:placement |recruitment )?(?:agent|consultant)",
        "The intermediary's authority is unclear.",
        "Ask the employer to confirm the agent’s authorization.",
    ),
}
PAYMENT = re.compile(r"(?<!\w)(?:" + PAY + r")(?!\w)")
MISSING = (
    "Employer unclear",
    "",
    "No employer was entered or recognized.",
    "Request the employer’s full name and official careers page.",
)
EMPLOYER = (
    r"\b(?:pvt\b|ltd\b|limited\b(?! slots| time| period)|inc\b|llp\b|corp\b|(?:employer|company):\s*\w)"
)
BOUNDARY = re.compile(r"[.!?;।]|\b(?:but|however|except|instead|lekin|magar|although|yet)\b")
DENIAL = (
    r"(?:no|never|without|do not|don't|won't|will not|not|avoid|mat|neither)"
    r"(?: (?:ask|asks|for|require|charge|collect|request|pay|make|send|share|provide|"
    r"take|demand|a|an|the|any|to|you|ever|applicants|candidates|your|from|our|"
    r"directly|indirectly|kindly|upfront|refundable|mandatory|us|laptop|document|"
    r"internship|equipment|money|fees?|is|are|processing|security|onboarding|delivery)){0,12}"
)


def negated(text, match, key):
    """Scope denials to a clause, including coordinated lists of warnings."""
    left = BOUNDARY.split(text[max(0, match.start() - 180) : match.start()])[-1].strip()
    right = text[match.end() : match.end() + 80]
    if re.search(r"\b" + DENIAL + r"$", left):
        return True

    # Denials can cover lists. A new imperative after a comma starts a fresh request.
    denial = re.search(r"\b(?:never|do not|don't|will not|won't|no|without)\b", left)
    if denial:
        tail = left[denial.end() :]
        prior_item = re.search(
            r"\b(?:fees?|payment|charges?|deposit|otp|password|pin|money|pay|credentials)\b", tail
        )
        join = re.search(
            r"(?:,|\b(?:or|nor|and))(?: (?:a|an|any|the|your|pay|share|send|provide|training|registration)){0,4}$",
            tail,
        )
        command = re.match(r"(?:pay|send|transfer|deposit|enter|submit|share|provide)\b", match.group())
        if prior_item and join:
            if not command:
                return True
            if denial.group() not in ("no", "without") and join.group().startswith(("or", "nor", "and")):
                return True
    if re.match(
        r" (?:is |are |will be )?(?:not (?:required|needed|charged|payable|applicable)|nahi|nahin|mat karo|waived|prohibited|free|नहीं)",
        right,
    ):
        return True
    return False


def indicators(text, company="", payments=None):
    spans = list(sentences(text))
    if payments is None:
        payments = payment_findings(text, PAYMENT)
    text = clean(text).replace("’", "'")
    findings = []
    rules = dict(RULES)
    # A repeated organization name after an offer clause also identifies an employer.
    # The name is a text clue only. It does not authenticate the organization.
    named = re.search(
        r"\b(?:internship|position|role|offer)\b[^.!?;]{0,85}?\b(?:at|with|from) "
        r"([a-z][\w&.-]+ [a-z][\w&-]+)\b",
        text,
    )
    repeated_name = named and text.count(named.group(1)) >= 2
    if (
        not repeated_name
        and clean(company) in ("", "na", "n/a", "unknown", "confidential", "-")
        and not re.search(EMPLOYER, text)
    ):
        rules["employer"] = MISSING
    for key, (name, pattern, why, action) in rules.items():
        if key == "tasks" and not re.search(
            r"whatsapp|telegram|earn|income|extra cash|work from home|paid|commission|per task|₹|rupees|कमाए|कमाई",
            text,
        ):
            continue
        phrase, sentence, page = "", "", None
        if key == "payment":
            item = next((p for p in payments if p["status"] == "Demand"), None)
            if not item:
                continue
            phrase, sentence, page = item["phrase"], item["sentence"], item["page"]
        elif pattern:
            for number, raw, line in spans:
                hit = next(
                    (
                        m
                        for m in re.finditer(r"(?<!\w)" + pattern + r"(?!\w)", line)
                        if not negated(line, m, key)
                        and not (
                            key == "credentials"
                            and re.search(r"payroll|salary credit", line)
                            and re.search(r"after (?:joining|onboarding)|secure portal", line)
                            and not re.search(
                                r"otp|cvv|password|\bpin\b|credentials|login|whatsapp|telegram", line
                            )
                        )
                        and not WARNING.search(
                            BOUNDARY.split(line[max(0, m.start() - 220) : m.start()])[-1]
                        )
                        and not (
                            key == "urgency"
                            and re.search(r"accept(?:ance)?|confirm your attendance", line)
                            and not re.search(r"pay |cancel|lose", line)
                        )
                    ),
                    None,
                )
                if hit:
                    phrase, sentence, page = hit.group(), raw, number
                    break
            if not phrase:
                continue
        findings.append(finding(key, name, why, action, sentence, page, phrase))
    return findings


def finding(key, name, why, action, sentence="", page=None, phrase=""):
    points = WEIGHTS[key]
    return dict(
        key=key,
        name=name,
        phrase=phrase,
        sentence=sentence,
        page=page,
        impact=(
            "Critical"
            if key in ("credentials", "payment")
            else "High" if key == "identity" else "Medium" if points >= 12 else "Low"
        ),
        severity=category(points),
        points=points,
        explanation=why,
        action=action,
        quality="Text match" if sentence else "Missing information",
    )


def band(score):
    return next(name for floor, name in RISK_BANDS if score >= floor)


def category(score):
    return "High" if score >= HIGH else "Medium" if score >= MEDIUM else "Low"


def grouped(flags):
    """Count the strongest signal in closely related pairs once."""
    keys = {f["key"] for f in flags}
    for item in flags:
        if (item["key"] == "urgency" and "pressure" in keys) or (
            item["key"] == "email" and "identity" in keys
        ):
            item["points"] = 0
            item["explanation"] += " Included in the related stronger warning."
    return flags


def assess(flags, suspicious):
    flags = list({f["key"]: f for f in flags}.values())
    bonus = ML_POINTS if suspicious else 0
    score = min(100, sum(f["points"] for f in flags) + bonus)
    return dict(score=score, level=category(score), flags=flags, bonus=bonus)
