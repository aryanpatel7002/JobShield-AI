"""Bilingual, rule-based answers grounded in the current scan."""
import re

from src.guidance import INSUFFICIENT, REVIEW

REASONS = {
    "pressure": "Pressure mein decision mat lo. Placement cell se baat karo.",
    "documents": "ID documents jaldi ya chat par maange gaye hain. Official portal check karo.",
    "identity": "Company aur contact details match nahi ho rahi hain. HR se verify karo.",
    "agent": "Agent ko company ne authorize kiya hai ya nahi, check karo.",
    "links": "Link suspicious lagta hai. Official website khud kholo.",
    "terms": "Salary ya dates dobara check karo. Written clarification maango.",
    "payment": "Joining ya verification ke liye paise maange ja rahe hain. Refund ka promise bhi guarantee nahi hai.",
    "credentials": "Sensitive account details maangi gayi hain. OTP, PIN ya password share mat karo.",
    "tasks": "Simple tasks ya ratings ko payment ya chat se joda gaya hai. Payout ke liye wallet recharge mat karo.",
    "guarantee": "Selection pehle se pakka bataya gaya hai. Selection criteria written mein maango.",
    "interview": "Interview skip karne ki baat hai. Poochho ki selection kaise hoga.",
    "income": "Kam waqt mein zyada kamai ka claim hai. Salary breakdown aur working hours maango.",
    "urgency": "Jaldi decision lene ka pressure hai. Pehle verify karo.",
    "email": "Personal email mili hai. Company ke official domain se cross-check karo.",
    "employer": "Company ka naam clear nahi hai.",
    "channel": "WhatsApp ya Telegram par recruiter ki identity confirm nahi hoti.",
}
MISSING = {
    "employer name": "company ka naam",
    "job title": "role ka naam",
    "specific responsibilities": "roz ka kya kaam hoga",
    "official application or recruiter contact": "official application link ya HR contact",
}
VERIFY = (
    "Find the vacancy on the company’s careers page. Contact HR using details you find there and confirm the role and pay in writing.",
    "Company ke careers page par vacancy dekho. Wahan se HR ka contact lekar role aur salary written mein confirm karo.",
)
PAY = ("Don’t pay to reserve a job, even if a refund is promised. Never share an OTP, PIN or password.",
       "Job reserve karne ke liye paise mat do, chahe refund ka promise ho. OTP, PIN ya password kabhi share mat karo.")
START = ("Open Scan Job and paste the posting, or use Upload Offer Letter. Review the text, select Analyze Job, then ask me why.",
         "Scan Job mein posting paste karo ya Upload Offer Letter se file daalo. Text check karke Analyze Job dabao, phir mujhse reason poochho.")
HELLO = ("Hi, I’m Shield! How can I help? Ask about your scan, fees or how to verify a recruiter.",
         "Namaste! Main Shield hoon. Kaise madad karun? Scan ka reason, fees ya recruiter verification ke baare mein poochho.")


def language(question, mode="Auto", previous=False):
    if mode != "Auto":
        return mode == "Hinglish"
    if re.search(r"\b(kya|kyu+n?|kyon|kaise|hai+n?|h[ae]|yeh?|iss|mujhe|mera|meri|kare|karu[n]?|batao|samjhao|nahi|nahin|paise|paisa|ka|ki|ke|mein|aur|du|doon|sahi|namaste|hinglish)\b", question.lower()):
        return True
    if re.search(r"\b(why|what|how|is|should|can|english|explain|this|my|hello)\b", question.lower()):
        return False
    return previous


def explain(result, hi):
    level, score = result["level"], result["score"]
    if level == INSUFFICIENT:
        intro = ("Too little information to judge this offer.", "Offer judge karne ke liye details kam hain.")[hi]
    elif level == REVIEW:
        intro = ("The model found suspicious wording without a major rule match. Review manually.",
                 "Model ko wording suspicious lagi, lekin koi bada rule match nahi hua. Details manually check karo.")[hi]
    else:
        intro = f"{result.get('band',level)} risk · {score}/100. "
        intro += {
            "Low": ("No major warning matched. This does not prove the job is safe.", "Koi bada warning sign nahi mila. Safety ki guarantee nahi hai."),
            "Medium": ("Check the warnings before proceeding.", "Aage badhne se pehle warnings check karo."),
            "High": ("Pause before proceeding.", "Abhi ruk jao aur pehle verify karo."),
        }[level][hi]
    lines = [intro]
    for flag in sorted(result["flags"], key=lambda f: -f["points"]):
        reason = REASONS[flag["key"]] if hi else flag["explanation"]
        points = f" (+{flag['points']})" if score is not None else ""
        lines.append(f"• {flag['name']}{points} — {reason}")
    if score is not None:
        if result["bonus"]:
            lines.append(f"• ML (+{result['bonus']}) — " + ("Model ko wording suspicious lagi." if hi else "The model flagged the wording."))
        elif result["ml"] == "Ordinary pattern":
            lines.append("Model ko wording normal lagi." if hi else "The model found an ordinary wording pattern.")
        lines.append(("Score 100 tak hai, fraud ka percentage nahi." if hi else "Points are capped at 100 and do not represent a fraud probability."))
    if result["missing"]:
        lines.append(("Ye details maango — " if hi else "Ask for these details — ") +
                     ", ".join(MISSING[m] if hi else m for m in result["missing"]) + ".")
    if any(a.startswith("The letter describes an unpaid") for a in result["actions"]):
        lines.append(("This role appears unpaid. Confirm hours and costs in writing.", "Role unpaid lagta hai. Hours aur costs written mein confirm karo.")[hi])
    keys = {f["key"] for f in result["flags"]}
    if keys & {"payment", "credentials", "tasks"}:
        lines.append(PAY[hi])
    lines.append(VERIFY[hi])
    return "\n\n".join(lines)


def answer(question, result=None, hi=False):
    words = set(re.findall(r"\w+", question.lower()))
    if words & {"upload", "scan", "pdf", "jpg", "docx"} and words & {"how", "kaise", "upload"}:
        return START[hi]
    if words & {"fee", "fees", "pay", "money", "payment", "otp", "pin", "password", "deposit", "paise", "paisa", "upi", "refund", "refundable"}:
        if result and words & {"why", "kyu", "kyun", "reason", "score"}:
            return explain(result, hi) if any(f["key"] in {"payment", "credentials"} for f in result["flags"]) else PAY[hi] + "\n\n" + explain(result, hi)
        return PAY[hi] + " " + VERIFY[hi]
    if words & {"why", "kyu", "kyun", "kyon", "reason", "reasons", "explain", "samjhao", "score", "risk", "safe", "unsafe", "safety", "scam", "fraud", "fake", "real", "genuine", "legit", "sahi", "trust", "accept", "apply", "result", "flags", "details", "missing", "verdict"}:
        if result:
            return explain(result, hi)
        return ("I don’t have a scan yet. " if not hi else "Abhi scan nahi hua hai. ") + START[hi]
    if words & {"next", "verify", "verification", "check", "karu", "karun", "kare", "hr", "recruiter", "company", "whatsapp", "telegram"}:
        if result and not hi:
            return "\n\n".join(dict.fromkeys(result["actions"]))
        if result:
            return explain(result, hi)
        return VERIFY[hi]
    if words & {"intern", "internship", "stipend", "unpaid"}:
        return ("Ask your placement cell to confirm the mentor, hours, stipend and any costs. An unpaid internship alone doesn’t prove fraud.",
                "Placement cell se mentor, hours, stipend aur costs confirm karo. Sirf unpaid hone se internship fake prove nahi hoti.")[hi]
    if words & {"hi", "hey", "hello", "namaste", "help", "madad"}:
        return HELLO[hi]
    return ("I can explain your latest scan or help you check a recruiter. Try “Why this score?” or “Should I pay a fee?”",
            "Main latest scan samjha sakta hoon. Poochho “Ye job safe hai?” ya “Fees du?”")[hi]
