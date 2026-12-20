# Offer review · Rules v3

## Reproduce the original bug

Paste “We do not charge recruitment fees or require a security deposit.” in Scan Job.
Then try a second version with “However, you must pay a registration fee of ₹2,999 by Friday.”

The first sentence gave a payment warning of 65 points at revision f23ca3d. It reproduced directly and after PDF extraction with a line break between “security” and “deposit”. The normalizer kept “do not”. The original rule required an uninterrupted list of familiar words between a denial and a matched phrase. “Recruitment” and the coordinated verb phrase broke that match, and the shorter list fallback did not recognize “or require a”. The SVM did not create those points.

The scanner now preserves raw sentence and page spans, uses normalized copies for matching, divides statements at contrast words and new obligations, and handles linked denials, employer-paid costs, salary contexts, informational mentions and selected reported warnings. Positive wording does not deduct points. Matching demands count once even when repeated. A mixed sentence cannot be highlighted as reassurance. A refusal with a cancellation threat may itself imply a payment requirement.

## Acceptance checks

The synthetic Nexora Global Tech offer has a Junior Data Scientist title, ₹50,000 monthly and ₹6,00,000 annually. It returns zero payment points, low content risk, consistent pay and an unverified employer. The whole offer lacks specific duties, so the app withholds an overall number. Adding a mandatory fee still triggers a strong warning. The two-page browser example has a real demand on page two and the waiver on page one. It produced 65 points with an ordinary model pattern.

| Payment context regression set | Original | Rules v3 |
| --- | ---: | ---: |
| Non-demands incorrectly flagged, out of 36 | 8 | 0 |
| Demands missed, out of 36 | 9 | 0 |
| Correct decisions, out of 72 | 55 | 72 |

These are development regressions in [payment_context.json](../data/samples/payment_context.json). They cover English and selected Hindi and Hinglish phrases. They do not estimate performance on new documents. The existing 52 Indian scenarios remain separate from both this set and classifier training.

## Reading a scan

1. Paste a posting or upload a file. Review the extracted text and correct the fields. Text changes affect evidence. Field changes affect structured checks. PDF page citations follow the extracted page boundaries and may shift after editing.
2. Content risk shows points from text rules. The overall gauge also includes document and employer discrepancies and the model contribution. The score stops at 100. Each rule contributes once. An unknown employer, absent reference, missing signature or missing address adds zero. A substantial warning remains visible on an incomplete scan.
3. Expand evidence for the sentence, page where available, match quality, points, reason and action. Red indicates strong warnings, orange indicates concerns, green shows waivers or passing checks, blue provides context and grey marks unknowns. Review quoted content carefully. Bare fee labels can still be ambiguous. Payment details show recognized amounts, purpose, recipient, timing and explicit obligations when present. A missing item does not prove it was omitted.
4. Employer verification compares supplied names, domains, selected free and disposable email providers, spelling, short links and available contacts. It never visits extracted URLs. “Invalid Domain” describes syntax or reserved endings. “Inconsistent Information” warrants comparison. “Unverified” and “Verification Unavailable” provide no evidence of fraud. Verified and partially verified outcomes are reserved for future authoritative checks. Compare company records at [MCA](https://www.mca.gov.in/) or use the [GST taxpayer search](https://services.gst.gov.in/services/searchtp) with the [portal guide](https://tutorial.gst.gov.in/userguide/taxpayersdashboard/Search_Taxpayer_manual.htm). Independently confirm the exact vacancy with the employer.
5. Document analysis compares joining and issue dates, repeated labelled fields, monthly and annual salary, gross and the listed basic, HRA and allowance. It assumes recurring monthly figures and allows one unit of rounding. Roles with additional pay components need manual review. CTC, bonuses and net pay are kept separate. The high-pay prompt combines an INR threshold with limited experience, short hours or promised selection. No market-rate feed is used.
6. PDF metadata, signature fields and embedded URI links are informational. The scanner does not validate certificate chains or identify signature images. Signature verification needs a trusted validation workflow. Logos, metadata and templates can be copied.
7. Download the report and check its contents before sharing. Names found in candidate and HR fields, contacts, links, long numbers and selected identifiers are masked where recognized. Other text and filenames can still identify someone. Use private localhost for sensitive material.

## Model audit

The source has 17,880 postings including 866 fraud labels. Blank descriptions, contradictory duplicates and duplicate texts are excluded. Normalized word sets with Jaccard similarity of at least 0.8 form connected groups before stratified splitting. Similar templates with lower overlap can still cross folds. The grouped split contains 9,556 training rows, 3,142 validation rows and 3,172 test rows. The validation threshold maximizes fraud F1. The model uses a margin without a calibrated probability.

| Candidate | Validation fraud F1 |
| --- | ---: |
| Multinomial NB | 53.29% |
| Balanced logistic regression | 68.46% |
| Balanced word TF-IDF Linear SVM | 74.51% |
| SVM with extra character 3–4 grams and recruitment indicators | 70.20% |

The word model stays in production. The additional character branch uses at most the first 1,600 characters and 30,000 features. The evaluation also varies the ML contribution across 0, 10, 20 and 30 points at a fixed 30-point screening cutoff on validation descriptions. The 30-point option had the highest F1 in that sweep. It is retained. That experiment excludes the abstention policy, structured field checks and file extraction. Individual signal weights and the five report bands remain starting heuristics without probability calibration. Labelled postings contain few explicit fee requests and do not validate letter authenticity.

On the unchanged test split, the original classifier reproduced 3,001 true negatives, 25 false positives, 40 false negatives and 106 true positives. Accuracy was 97.95%, precision 80.92%, recall 72.60%, F1 76.53%, false positive rate 0.83%, false negative rate 27.40%, trapezoidal PR-AUC 81.93% and average precision 81.96%. See [audit results](upgrade_metrics.json). No user feedback or synthetic letter was used for fitting.

Run these from the project root after the README setup. The evaluation requires the original dataset and a matching trusted model. It writes aggregate results to docs/upgrade_metrics.json and leaves trained artifacts untouched.

```powershell
python -m pytest -q
python -m src.prepare_data --download
python -m src.evaluate_upgrade
```

## Deployment and limitations

Follow the [Windows setup](../README.md#windows-quick-start) and [.env.example](../.env.example). Set variables in the shell. The app does not load .env automatically. No API key is needed. Use local Antiword for DOC and Tesseract data for images. Debian packages are in packages.txt. Devanagari report text needs Nirmala on Windows or Noto Sans Devanagari on Linux. Complex script rendering may vary by viewer.

The scanner uses field labels, spelling patterns and clause rules. It cannot fully understand every language, complex table, role, alias, conditional statement, pay period or multi-column PDF. It can miss text embedded in images on text-heavy pages. Review OCR against the original. Missing readable pages suppress the overall score. Report evidence and structured fields are estimates. No DNS, registry, careers-page, salary-market, certificate or employer API runs automatically. Such integrations would require reliable data or an authorized service. Embedded links are displayed as text only.

History is disabled on the public site. On private localhost, enable JOBSHIELD_LOCAL=1 and choose Save summary locally. Optionally retain the redacted PDF. The scan table stores summary fields. Related reports and feedback use separate SQLite tables with deletion cascades. Search summaries, filter by the legacy groups, compare two IDs and download retained reports from Scan History. Old summary-only records cannot reconstruct a PDF. Feedback is one editable assessment per saved scan and is never used for automatic retraining. Local files are not encrypted by the app. Protect the machine and backups.

## File inventory

| File | Change |
| --- | --- |
| .env.example | Added |
| README.md | Modified |
| app.py | Modified |
| assets/styles.css | Modified |
| data/samples/payment_context.json | Added |
| docs/OFFER_REVIEW.md | Added |
| docs/upgrade_metrics.json | Added |
| packages.txt | Modified |
| pages/1_Scan_Job.py | Modified |
| pages/2_Upload_PDF.py | Modified |
| pages/4_History.py | Modified |
| pages/5_Model_Performance.py | Modified |
| pages/6_About.py | Modified |
| pages/7_How_It_Works.py | Modified |
| requirements.txt | Modified |
| src/assistant.py | Modified |
| src/config.py | Modified |
| src/database.py | Modified |
| src/document_analyzer.py | Added |
| src/documents.py | Modified |
| src/employer_verifier.py | Added |
| src/evaluate_upgrade.py | Added |
| src/payment_detector.py | Added |
| src/pdf_parser.py | Modified |
| src/predict.py | Modified |
| src/report_generator.py | Modified |
| src/risk_engine.py | Modified |
| src/ui.py | Modified |
| tests/test_assistant.py | Modified |
| tests/test_upgrade.py | Added |
