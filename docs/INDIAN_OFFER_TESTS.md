# JobShield AI · Indian recruitment scenarios

These 52 hand-written examples simulate applicant messages. They check behavior and are separate from the Kaggle data. Some expectations allow a range of outcomes. Passing these checks does not estimate real-world accuracy.

The first 36 rows compare the original app with the updated version. The remaining 16 compare the first revision with the final revision. The first revision missed a wallet top-up demand and flagged an employer-paid courier and a coordinated list of warnings. These three examples became regression tests after correction.

Review means only the classifier raised a concern without a major rule match. Insufficient information means the message was too thin to score. A low result cannot confirm an employer.

## Original comparison

| Scenario | Earlier | Final | Final rule matches |
| --- | --- | --- | --- |
| Internship | Low · 0 | Low · 0 | None |
| Fee and OTP | High · 100 | High · 100 | Payment request, Sensitive credentials, Guaranteed selection, Interview bypass, Time pressure, Chat platform, Employer unclear |
| Refundable verification | Low · 0 | High · 65 | Payment request |
| Fraud disclaimer | High · 100 | Low · 0 | None |
| Vague role | Low · 5 | Insufficient information | Employer unclear |
| Payroll duties | Medium · 30 | Review | None |
| Product ratings | Low · 15 | High · 65 | Paid online tasks, Chat platform, Employer unclear |
| Rs payment | High · 100 | High · 100 | Payment request, Employer unclear |
| Laptop courier | Low · 5 | High · 70 | Payment request, Employer unclear |
| Document check | High · 70 | High · 70 | Payment request, Employer unclear |
| Certificate | Low · 5 | High · 70 | Payment request, Employer unclear |
| Accommodation | High · 70 | High · 70 | Payment request, Employer unclear |
| WhatsApp tasks | Medium · 45 | High · 95 | Paid online tasks, Chat platform, Employer unclear |
| Google maps | Low · 15 | High · 65 | Paid online tasks, Chat platform, Employer unclear |
| Telegram recharge | High · 100 | High · 100 | Payment request, Chat platform, Employer unclear |
| Hinglish placement | Low · 5 | High · 100 | Payment request, Guaranteed selection, Employer unclear |
| Hindi registration | Medium · 35 | High · 100 | Payment request, Employer unclear |
| Hindi caution | Low · 5 | Insufficient information | Employer unclear |
| UPI credentials | Low · 5 | High · 80 | Sensitive credentials, Employer unclear |
| Non-negated second clause | High · 100 | High · 100 | Payment request, Employer unclear |
| Separate instruction | High · 100 | High · 100 | Payment request, Employer unclear |
| Campus developer | Low · 0 | Low · 0 | None |
| Payroll stipend | High · 95 | Review | None |
| Recruiter Gmail | Low · 8 | Low · 8 | Personal email |
| Telegram for support | Low · 10 | Low · 10 | Chat platform |
| No offer | Low · 5 | Insufficient information | Employer unclear |
| Hinglish warning | Low · 5 | Insufficient information | Employer unclear |
| Remote equipment | High · 65 | Low · 0 | None |
| Task unlock | High · 70 | High · 70 | Payment request, Employer unclear |
| Fake WFH income | High · 70 | High · 100 | Paid online tasks, Unusual earnings promise, Employer unclear |
| Hindi demand | Low · 5 | High · 100 | Payment request, Guaranteed selection, Employer unclear |
| Short demand | Rejected | High · 100 | Payment request, Employer unclear |
| UPI salary | High · 95 | Review | None |
| QA payroll | Low · 0 | Low · 0 | None |
| Mixed warning | High · 100 | High · 70 | Payment request, Employer unclear |
| College lab | Low · 0 | Low · 0 | None |

[Read the full synthetic messages and expected outcomes](../data/samples/india_offers.json)

## Follow-up comparison

| Scenario | Earlier | Final | Final rule matches |
| --- | --- | --- | --- |
| Courier waiver | High · 65 | Low · 0 | None |
| ID card | High · 70 | High · 70 | Payment request, Employer unclear |
| Token refund | High · 70 | High · 70 | Payment request, Employer unclear |
| Devanagari PIN | High · 80 | High · 80 | Sensitive credentials, Employer unclear |
| UPI QR | High · 70 | High · 70 | Payment request, Employer unclear |
| Coordinated safety | High · 65 | Low · 0 | None |
| Contradictory message | High · 100 | High · 100 | Payment request, Employer unclear |
| Hinglish charge | High · 70 | High · 70 | Payment request, Employer unclear |
| Hindi refusal | Insufficient information | Insufficient information | Employer unclear |
| Typing fragment | Insufficient information | Insufficient information | Employer unclear |
| Research stipend | Low · 0 | Low · 0 | None |
| Remote review bait | High · 95 | High · 95 | Paid online tasks, Chat platform, Employer unclear |
| Training waiver | Low · 0 | Low · 0 | None |
| Telegram only | Insufficient information | Insufficient information | Chat platform, Employer unclear |
| Fake release | Insufficient information | High · 100 | Payment request, Employer unclear |
| Campus invitation | Low · 0 | Low · 0 | None |

[Read the full synthetic messages and expected outcomes](../data/samples/india_followup.json)

## Reproduce the checks

Run the following in the project folder using the bundled model.

```powershell
python -m pytest -q tests/test_indian_offers.py tests/test_risk_engine.py tests/test_app.py
```

The original SVM remains unchanged. The heuristics can miss new phrasing and sarcasm, and may misinterpret quoted warnings or legitimate work. The duties check uses English phrases. Hindi and Hinglish coverage is limited to selected patterns.