# JobShield AI V4
**Scan Before You Apply.**

**[Open JobShield AI on Streamlit](https://jobshieldd-ai.streamlit.app/)** · [V4 changes, audit, validation and Docker setup](docs/V4.md).

Tap the sun or moon in the top-left corner to change appearance. Your choice stays active across pages for this session.

**Ask Shield** in English or Hinglish from the sidebar or a scan result. Try “Why this score?” or “Ye job safe hai?” The rule-based chat explains the current findings and missing details, with no external chatbot API. It keeps up to ten exchanges in the session. Clear the conversation anytime. Use the scanner for new offers. Shield cannot authenticate employers.

Try a sample offer on **Scan Job**. The public demo processes uploads on Streamlit Community Cloud with persistent history disabled. Use synthetic examples and keep personal documents private.

JobShield AI helps students and first-time applicants review job postings and offer letters in photos, PDFs, text and Word documents. It combines a linear SVM with language rules for recruitment fees, credential requests and paid online tasks. Every result includes practical verification steps.

**[Try the examples](#quick-demo) · [Evaluation](#results-from-the-supplied-training-run) · [Project report](docs/PROJECT_REPORT.md) · [Viva questions](docs/VIVA_QUESTIONS.md) · [Cross-questions](docs/CROSS_QUESTIONS.md)**

| Historical classifier evaluation | Application checks |
| --- | --- |
| 3,172 held-out postings · 80.92% precision · 72.60% recall · 76.53% fraud F1 | 52 synthetic Indian recruitment scenarios · 357 tests with the dataset, demonstration PDF and OCR data present |

The classifier missed 40 of 146 fraud-labeled postings. A low score cannot establish that an employer is genuine.

## V4 document review

Choose **Scan Message** for a pasted conversation or email. Upload an offer to inspect editable fields and a monthly and annual pay table. The result separates employer evidence from payment demands. Settings & Privacy includes session controls and fraud awareness. Search and compare local scans by risk band and review optional feedback privately.

## Earlier offer review upgrade

Read the [change guide and before-and-after results](docs/OFFER_REVIEW.md) and [example configuration](.env.example). The original fee denial now receives zero payment points. The clause checks distinguish later demands, salary statements, refunds and selected anti-fraud warnings. Across 72 synthetic payment cases the previous rules made 17 errors and the revised rules made zero. These tests measure specific examples only.

- Correct extracted company, candidate, pay, dates, role and contact fields before scanning. Check the editable preview and page references.
- Expand evidence highlights, payment details, offline employer checks and document analysis. Compare pay components and dates, inspect PDF metadata and see signature limitations.
- Download a numbered report with evidence, redaction, scan ID and next steps. Check for personal details before sharing.
- In private local mode, search and compare scans, save feedback and optionally retain redacted PDF reports for download.

## Quick demo

After [setup](#windows-quick-start), open **Scan Job**, choose a synthetic example, select **Load Sample**, then **Analyze Job**.

| Example | What to look for |
| --- | --- |
| Refundable verification | A payment request can trigger a warning even when the offer promises a refund. |
| Fraud disclaimer | A warning against paying a registration fee should not count as a demand. |
| Vague message | The scanner asks for missing details and withholds a score. |

Explore the [executed notebook](notebooks/exploratory_analysis.ipynb), [English and Hinglish code guide](docs/CODE_EXPLANATION.md) and [scenario results](docs/INDIAN_OFFER_TESTS.md).

## What you can do

- Analyze a pasted job or internship with optional title, company, recruiter email, salary, location, experience and employment type.
- Upload a JPG, JPEG, PNG, PDF, TXT, DOCX or DOC up to 20 MB. Review and edit the extracted text before scanning.
- Compare the classifier decision, signed word contributions, matched warnings and a combined 0–100 point gauge. Export a PDF summary.
- Choose a synthetic example from Scan Job. Use the Indian challenge set for rule regression tests only.
- Opt in to local summaries, explore filtered Plotly trends, export CSV and delete individual or all records.
- Review model comparisons, confusion matrix and precision-recall curve. An absent or mismatched model activates Rule-Based Demo Mode.

## Windows quick start

Clone this repository or extract the ZIP. Open PowerShell in the directory containing app.py. Install 64-bit Python 3.11 first. Training needs CPU and RAM but no GPU, credentials, paid services or API key.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.setup_ocr
python -m pytest -q
$env:JOBSHIELD_LOCAL = "1"
python -m streamlit run app.py --server.address localhost
```

Open the local URL printed by Streamlit. Stop with Ctrl+C. After installation, double-click **run_app.bat** for the same private launch. If PowerShell blocks activation, substitute **.\.venv\Scripts\python.exe** for **python** in each subsequent command. For a session without persistent history, omit the environment flag in a fresh shell and run **python -m streamlit run app.py**.

## Uploading an offer

Choose **Upload Offer Letter**, select one file, correct any extraction errors and click **Analyze Job**. Title and employer fields are optional. The scanner evaluates the editable text. It cannot authenticate a logo, signature or stamp.

- **TXT** accepts UTF-8 plain text. Binary and invalid encodings are rejected.
- **Photos** support JPG, JPEG and PNG. Use an upright, clear image up to 32 megapixels and 12,000 pixels per side.
- **PDFs** support up to 15 unlocked pages. The scanner uses selectable text when possible and tries OCR on image pages with little text. Check mixed pages for omitted content.
- **Word** supports DOCX paragraphs, tables, headers and footers and older binary DOC files. Embedded pictures are not read in Word. Export image-based Word files to PDF first.
- Each file is limited to 20 MB and 50,000 extracted characters. Large, complex or encrypted files can be rejected. Private documents are best processed on a local machine.

The optional local OCR setup downloads and verifies English and Hindi [Tesseract fast language data](https://github.com/tesseract-ocr/tessdata_fast). The classifier is English-first. Legacy DOC support needs Antiword on PATH. If unavailable, save as DOCX. Community Cloud installs the language data and Antiword via packages.txt. No document is sent to an external OCR service. A legacy DOC uses a temporary file during conversion, removed when processing ends.

## Dataset and reproducible training

The included verified model runs without the raw data. The CSV is excluded from Git and the ZIP. Source: [Shivam Bansal, Real or Fake? Fake Job Posting Prediction](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction). Respect the dataset terms. Use a clean copy of the original data.

```powershell
python -m src.prepare_data --download
python -m src.train_model
python -m pytest -q
python -m notebook notebooks/exploratory_analysis.ipynb
```

If the public endpoint fails, download the ZIP manually from Kaggle, sign in if prompted and extract **fake_job_postings.csv** into **data/raw/**. Run **python -m src.prepare_data** to validate it. Training detects this file automatically. The preparation command checks the schema, IDs, binary labels and description availability. Training excludes blank descriptions, contradictory identical texts and repeats. Retraining overwrites the classifier, metrics and source hash manifest. Restart Streamlit afterward.

## Architecture

```mermaid
flowchart TD
    A[Kaggle CSV] --> B[Validate and deduplicate]
    B --> C[Group similar descriptions and split]
    C --> D[Fit TF-IDF and classifiers on training folds]
    D --> E[Choose validation F1 and threshold]
    E --> F[Evaluate once on held-out test]
    F --> G[Pipeline and metrics]
    H[Form, image, PDF or Word text] --> I[Normalize text]
    I --> J[Contextual rules]
    I --> K[Classifier and term contributions]
    G --> K
    K --> L[Combined risk points]
    J --> L
    L --> M[Streamlit and ReportLab]
    L --> N[Opt-in SQLite summaries]
    N --> O[Plotly dashboard]
```

| Location | Contents |
| --- | --- |
| app.py, pages/, assets/, .streamlit/ | Home, seven pages, CSS and theme |
| src/ | Configuration, preparation, training, inference, explanations, rules, UI, database and PDFs |
| data/raw/, data/processed/, data/samples/ | Local CSV, optional intermediates, synthetic demos and challenges |
| notebooks/ | Jupyter exploration with pandas, NumPy, Matplotlib and Seaborn |
| models/ | Scikit-learn pipeline serialized with Joblib and JSON metrics |
| database/ | Local SQLite file created automatically |
| tests/, docs/ | Pytest cases, project report, viva and bilingual code guide |

## Results from the supplied training run

17,880 raw rows include 866 fraud labels. Cleaning retained 15,870 postings in 12,239 groups. Similarity uses Jaccard overlap of at least 0.80 on normalized description word sets. Connected groups stay together across stratified partitions. Split sizes were 9,556 train, 3,142 validation and 3,172 test. Grouping reduces leakage but cannot exclude all paraphrases or employer overlap.

| Classifier | Validation fraud F1 |
| --- | ---: |
| Majority baseline | 0.000 |
| Logistic regression | 0.685 |
| Multinomial Naive Bayes | 0.533 |
| Linear SVM | 0.745 |

**Linear SVM** won at margin −0.26137. Held-out accuracy 97.95%, precision 80.92%, recall 72.60%, fraud F1 76.53%, average precision 81.96%, ROC-AUC 96.50%. Of 146 fraudulent examples, 106 were detected and 40 missed. Of 3,026 legitimate examples, 25 triggered false alarms. These results apply to the classifier only. See [metrics.json](models/metrics.json) for curves and full precision.

## Applicant guidance

The sidebar groups pages into Main, My activity and Information. Choose **Scan Job** to load a sample message or **Upload Offer Letter** for images, PDFs, text or Word files. The result starts with a plain-language verdict and a checklist tailored to the offer. The report includes the same next steps.

- **Insufficient information** appears without points if specific duties are unclear or both role and employer are missing, unless a substantial warning takes priority. Recognition uses English duty terms and a minimum of eight words for duties. Explicit demands can be much shorter.
- **Review** appears without points if only the model raises concern and there is no rule worth 30 or more. Check the duties independently. Routine payroll or stipend language can affect a classifier.
- **Low** means no major warnings were detected. It never authenticates the offer. Unscored outcomes stay out of averages.
- Payment, credentials, online task offers, Hindi and Hinglish wording and employer-paid costs have targeted checks. Rule coverage remains incomplete.

See [the 52-scenario comparison](docs/INDIAN_OFFER_TESTS.md). Examples are synthetic behavioral tests. The underlying SVM and its historical metrics are unchanged.

## How to interpret an assessment

Each signal category counts once. Payment demands contribute 65 points and credential requests 75. A suspicious model result contributes 30 when scoring is appropriate. Missing employer information contributes zero. Scores stop at 100. The dashboard, chatbot and reports use Low 0–20, Mild 21–40, Suspicious 41–60, High 61–80 and Critical 81–100. Existing history groups retain Low 0–29, Medium 30–59 and High 60–100 for compatibility. The rules and thresholds in [config.py](src/config.py) are heuristics. Neither margin nor points are fraud probabilities.

The classifier uses title, company profile, description, requirements and benefits when present. At scan time the title and description are available, and other form details provide rule context. Positive TF-IDF × coefficient terms push toward the fraud class. The intercept and remaining terms also matter. Lower thresholds can recover missed cases and increase false positives.

## Privacy and responsible use

JobShield AI provides an automated risk assessment based on submitted information. It cannot guarantee that a job offer is genuine or fraudulent. Always verify recruitment offers through official company channels.

The app compares domains offline. Optional registry snapshots and local certificate trust roots are documented in the V4 guide. Neither establishes domain ownership or authorization to issue an offer. Historical English ads may poorly represent current Indian scams, offer letters and multilingual messages. Negations, quotes and formatting can confuse rules. Earnings checks use phrase patterns rather than market data. OCR may misread numbers or skip text. Use trusted files. Uploaded content is processed on the app host. Avoid entering secrets. The local summary contains UTC time, source, warning names, score, category and model details. Feedback and optional redacted reports are stored separately. The app never saves the original upload to history. Local mode is for one trusted user. Anyone with access to that instance can view its history.

## GitHub and Community Cloud

Keep the trusted model, metrics and src/trusted.json together. The hash check detects accidental replacement but cannot protect against malicious edits to the trusted source itself. Never deserialize arbitrary Joblib files.

On [Streamlit Community Cloud](https://share.streamlit.io), connect GitHub, choose Create app, select the repository and main branch, and set app.py as entry point. In Advanced settings select Python 3.11 if offered, then deploy. **Leave JOBSHIELD_LOCAL unset** so persistent history and analytics are disabled. Hosted documents are processed on the remote server. Use synthetic examples for public demos. [Deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## Future scope

Chrome extension, multilingual Hindi and Hinglish NLP, BERT comparisons, expanded OCR languages, FastAPI, live registry integrations, drift monitoring and consent-based feedback for retraining.

## Verification record

The bundled classifier was fitted on Windows under Python 3.13 with scikit-learn 1.7.2. On Python 3.11.9 the saved pipeline reproduced every reported held-out metric and confusion matrix. Python 3.11 ran all 14 notebook cells and passed the original 231 tests with the local CSV and OCR data present. Streamlit AppTest exercised the home page, seven subpages, sample scan, opt-in history and reruns. The local server started. Tests include extraction from synthetic photos, mixed scanned PDFs, DOCX tables and a PDF above the original 5 MB limit.

If a Windows Store installation cannot access the default pytest temp directory, use a new disposable folder for each run.

```powershell
python -m pytest -q --basetemp=".pytest_cache/run-$(New-Guid)"
```

Create the parent .pytest_cache folder first if necessary. Without the raw CSV, the schema test skips automatically.
