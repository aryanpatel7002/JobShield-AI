"""Decide whether a score is meaningful and build the applicant's checklist."""
import re
from src.preprocessing import clean
from src.config import MEDIUM

INSUFFICIENT = "Insufficient information"
REVIEW = "Review"
HEADLINES = {
    "Low": "No major warning signs detected",
    "Medium": "Check these warning signs before proceeding",
    "High": "Pause and verify this offer independently",
    INSUFFICIENT: "Insufficient information",
    REVIEW: "Model concern only · review the details",
}
DUTIES = (r"\b(?:maintain|plan|review|develop|test|assist|manage|prepare|build|support|process|"
          r"write|analy[sz]e|design|teach|coordinate|edit|answer|schedule|handle|implement|"
          r"create|monitor|research|deliver|reconcil|report|debug|collect|document|train|audit|"
          r"track|organize|conduct|perform|produce|troubleshoot|respond|resolv|sell|promot)\w*\b")
ROLE = r"\b(?:intern(?:ship)?|engineer|developer|designer|associate|analyst|assistant|executive|manager|trainee|accountant|specialist|teacher|consultant|editor|technician|representative|officer|coordinator)\b"


def guide(result, description, fields):
    text = clean(description)
    flags = result["flags"]
    keys = {f["key"] for f in flags}
    words = re.findall(r"[^\W\d_]+", text)
    missing = []
    if "employer" in keys:
        missing.append("employer name")
    if not clean(fields.get("title")) and not re.search(ROLE, text):
        missing.append("job title")
    # Boilerplate confidentiality and training terms do not describe actual duties.
    duties_text = re.sub(r"\b(?:training|designed to|building (?:no|number)|building,|maintain (?:strict )?confidentiality|professional development|"
                         r"development|training program|support your|support my|support (?:academic|personal)|"
                         r"support (?:the )?intern|support (?:your|their) academic)\b", " ", text)
    duties_text = re.sub(r"\bbuilding(?=\s*(?:,|\d|$))", " ", duties_text)
    if len(words) < 8 or not re.search(DUTIES, duties_text):
        missing.append("specific responsibilities")
    if not (clean(fields.get("email")) or re.search(r"@|careers|placement cell|application portal", text)):
        missing.append("official application or recruiter contact")

    # Weak context like a chat mention should not turn a vague message into a verdict.
    substantive = [f for f in flags if f["points"] >= MEDIUM]
    if not substantive:
        if ("specific responsibilities" in missing or
                ("job title" in missing and "employer name" in missing)):
            result.update(level=INSUFFICIENT, score=None)
        elif result["bonus"]:
            result.update(level=REVIEW, score=None)

    actions = [f["action"] for f in flags if f["severity"] == "High"]
    if result["level"] == REVIEW:
        actions.append("Compare the duties with the published vacancy. Ask the hiring team to clarify any unusual terms.")
        if re.search(r"payroll|invoices?|reconcil|payments?|stipend|bank transfer", text):
            actions.append("Check who pays whom. Routine payroll duties and stipend notices can confuse the model.")
    if missing:
        actions.append("Request the missing details — " + ", ".join(missing) + ".")
    actions.extend(f["action"] for f in flags if f["severity"] != "High" and f["key"] != "employer")
    if re.search(r"\bunpaid\b|\b(?:will not receive|no) (?:a )?(?:salary|stipends?|compensation)\b", text):
        actions.append("The letter describes an unpaid role. Confirm hours, learning goals and any costs in writing.")
    if "intern" in text + " " + clean(fields.get("title")):
        actions.append("Confirm the mentor, duration, stipend and certificate terms with your placement cell or official HR.")
    elif not clean(fields.get("salary")) and not re.search(r"salary|stipend|ctc|₹|\binr\b", text):
        actions.append("Get the pay, hours and employment terms in writing.")
    actions.append("Find the role on the employer’s careers page. Confirm the offer through an independently sourced HR contact.")
    result.update(headline=HEADLINES[result["level"]], actions=actions, missing=missing)
    return result
