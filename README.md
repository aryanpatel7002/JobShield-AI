# JobShield AI

JobShield AI helps first-time applicants spot suspicious language in job ads, recruiter messages and offer letters. It highlights the wording behind each warning and suggests what to verify with the employer.

[**Open the Streamlit demo**](https://jobshieldd-ai.streamlit.app/) · [Run locally](#windows-quick-start) · [Model evaluation](#results-from-the-supplied-training-run) · [Explore the notebook](notebooks/exploratory_analysis.ipynb)

**Use synthetic examples on the public demo.** The server processes uploads. Keep personal documents on your own machine. A low score cannot confirm that an offer is genuine.

## Quick demo

Can the scanner tell a payment request from a warning about fees? Open **Scan Job**, choose a sample under **Synthetic demonstration**, then select **Load Sample** and **Analyze Job**. Compare these [built-in examples](src/ui.py).

| Sample | Excerpt | What to check |
| --- | --- | --- |
| Refundable verification | “complete a refundable verification of Rs. 1,499” | The promise of a refund still leaves the applicant paying upfront. Look for the payment warning. |
| Fraud disclaimer | “We never ask you to pay a registration fee or share your OTP.” | The employer denies asking for money or credentials. Neither phrase should trigger a demand warning. |
| Vague message | “We have a part-time opportunity. Reply if interested.” | The scanner should ask for more information and withhold the score. |

Try **Ask Shield** after a scan. Ask “Why this score?” or “Ye job safe hai?” The rule-based assistant explains the current findings in English or Hinglish without an external chatbot API.

## How it works

1. **Review the input.** Paste a posting or conversation, or upload a document. Correct extracted text and check salary figures before analysis.
2. **Inspect the evidence.** A TF-IDF linear SVM identifies patterns in English job ads. Separate rules check context such as who pays a fee, whether a request is denied and whether a recruiter asks for credentials. Selected rules also cover Hindi and Hinglish.
3. **Decide what to verify.** Review highlighted phrases, missing details and the checklist. Export a PDF or compare previous scans if you enabled local history.

**Risk points are a heuristic.** A payment demand adds 65 points, a credential request adds 75 and a suspicious model result can add 30. The total is capped at 100. A score of 65 does not mean a 65% chance of fraud.

<details>
<summary>Scoring, unscored results and model explanations</summary>

- **Insufficient information** appears without points if specific duties are unclear or both role and employer are missing, unless a substantial warning takes priority. Recognition uses English duty terms and a minimum of eight words for duties. Explicit demands can be much shorter.
- **Review** appears without points if only the model raises concern and there is no rule worth 30 or more. Check the duties independently. Routine payroll or stipend language can affect a classifier.
- **Low** means no major warnings were detected. It never authenticates the offer. Unscored outcomes stay out of averages.
- Payment, credentials, online task offers, Hindi and Hinglish wording and employer-paid costs have targeted checks. Rule coverage remains incomplete.

Each signal category counts once. Missing employer information contributes zero. The dashboard, chatbot and reports use Low 0–20, Mild 21–40, Suspicious 41–60, High 61–80 and Critical 81–100. Existing history groups retain Low 0–29, Medium 30–59 and High 60–100 for compatibility. The rules and thresholds in [config.py](src/config.py) are heuristics. Neither margin nor points are fraud probabilities.

The classifier uses title, company profile, description, requirements and benefits when present. At scan time the title and description are available, and other form details provide rule context. Positive TF-IDF × coefficient terms push toward the fraud class. The intercept and remaining terms also matter. Lower thresholds can recover missed cases and increase false positives.

</details>

<details>
<summary>Upload formats, OCR and document limits</summary>

Choose **Upload Offer Letter**, select one file, correct any extraction errors and click **Analyze Job**. Title and employer fields are optional. The scanner evaluates the editable text. It cannot authenticate a logo, signature or stamp.

- **TXT** accepts UTF-8 plain text. Binary and invalid encodings are rejected.
- **Photos** support JPG, JPEG and PNG. Use an upright, clear image up to 32 megapixels and 12,000 pixels per side.
- **PDFs** support up to 15 unlocked pages. The scanner uses selectable text when possible and tries OCR on image pages with little text. Check mixed pages for omitted content.
- **Word** supports DOCX paragraphs, tables, headers and footers and older binary DOC files. Embedded pictures are not read in Word. Export image-based Word files to PDF first.
- Each file is limited to 20 MB and 50,000 extracted characters. Large, complex or encrypted files can be rejected. Private documents are best processed on a local machine.

The optional local OCR setup downloads and verifies English and Hindi [Tesseract fast language data](https://github.com/tesseract-ocr/tessdata_fast). The classifier is English-first. Legacy DOC support needs Antiword on PATH. If unavailable, save as DOCX. Community Cloud installs the language data and Antiword via packages.txt. No document is sent to an external OCR service. A legacy DOC uses a temporary file during conversion, removed when processing ends.

</details>

## Results from the supplied training run

The **linear SVM** flagged **106 of 146** fraud-labeled postings in the held-out set. It missed 40 and raised 25 false alarms. These figures measure the classifier alone. The combined score, OCR and chat are outside this evaluation.

| Actual label | Flagged | Unflagged | Total |
| --- | ---: | ---: | ---: |
| Fraud | 106 | 40 | 146 |
| Legitimate | 25 | 3,001 | 3,026 |
| **Total** | **131** | **3,041** | **3,172** |

**Precision 80.92% · Recall 72.60% · Fraud F1 76.53%**

Only 4.60% of test postings carried a fraud label. Predicting every posting as legitimate would achieve 95.40% accuracy while missing every fraud case. Fraud F1 captures the trade-off between precision and recall.

[Saved metrics and curves](models/metrics.json) · [Training code](src/train_model.py) · [V4 evaluation](docs/V4.md#evaluation)

<details>
<summary>Data splits, leakage controls and model comparison</summary>

17,880 raw rows include 866 fraud labels. Cleaning retained 15,870 postings in 12,239 groups. Similarity uses Jaccard overlap of at least 0.80 on normalized description word sets. Connected groups stay together across stratified partitions. Split sizes were 9,556 train, 3,142 validation and 3,172 test. Grouping reduces leakage but cannot exclude all paraphrases or employer overlap.

| Classifier | Validation fraud F1 |
| --- | ---: |
| Majority baseline | 0.000 |
| Logistic regression | 0.685 |
| Multinomial Naive Bayes | 0.533 |
| Linear SVM | 0.745 |

The selected SVM margin threshold was −0.26137. Held-out accuracy was 97.95%, average precision was 81.96% and ROC-AUC was 96.50%.

</details>

**Rule checks.** The [52 Indian recruitment scenarios](docs/INDIAN_OFFER_TESTS.md) test specific behaviors with synthetic messages. The [payment rule comparison](docs/OFFER_REVIEW.md) covers fee denials, refunds and later demands. Neither set estimates performance on live scams.

## Windows quick start

Install 64-bit **Python 3.11** and Git. The bundled model lets you scan text without downloading the training dataset, setting up OCR or providing an API key. If you extracted the ZIP, open PowerShell beside `app.py` and skip the first two commands.

```powershell
git clone https://github.com/aryanpatel7002/JobShield-AI.git
cd JobShield-AI
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

Open the local URL printed by Streamlit. Look for **Model online** on the home page. If the model is missing or mismatched, the app falls back to **Rule-Based Demo Mode**. Stop the server with Ctrl+C.

- **Photos and scanned PDFs** require OCR. Run `.\.venv\Scripts\python.exe -m src.setup_ocr` before restarting.
- **Local history** is optional. Set `$env:JOBSHIELD_LOCAL = "1"` before launch or use `run_app.bat`. Leave it unset on shared hosts.
- **Docker** instructions are in the [container guide](docs/V4.md#local-container).

## Development and testing

Run `.\.venv\Scripts\python.exe -m pytest -q` from the repository root. The [V4 test guide](docs/V4.md#reproduction-on-windows) describes optional fixtures, browser checks and signature tests. The reported 357-test run included the CSV, OCR packs and a demonstration PDF.

For a rule change, add a synthetic example and a counterexample that uses similar wording. For example, pair a request to pay a courier with a statement that the employer covers delivery. Include expected warnings and test results in the pull request. Keep real applicant data out of fixtures.

<details>
<summary>Dataset and reproducible training</summary>

Activate the environment with `.\.venv\Scripts\Activate.ps1` or replace `python` below with `.\.venv\Scripts\python.exe`.

The included verified model runs without the raw data. The CSV is excluded from Git and the ZIP. The data comes from [Shivam Bansal, Real or Fake? Fake Job Posting Prediction](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction). Respect the dataset terms. Use a clean copy of the original data.

```powershell
python -m src.prepare_data --download
python -m src.train_model
python -m pytest -q
python -m notebook notebooks/exploratory_analysis.ipynb
```

If the public endpoint fails, download the ZIP manually from Kaggle, sign in if prompted and extract **fake_job_postings.csv** into **data/raw/**. Run **python -m src.prepare_data** to validate it. Training detects this file automatically. The preparation command checks the schema, IDs, binary labels and description availability. Training excludes blank descriptions, contradictory identical texts and repeats. Retraining overwrites the classifier, metrics and source hash manifest. Restart Streamlit afterward.

</details>

<details>
<summary>Architecture and repository map</summary>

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
| app.py, pages/, assets/, .streamlit/ | Home, application pages, CSS and theme |
| src/ | Configuration, preparation, training, inference, explanations, rules, UI, database and PDFs |
| data/raw/, data/processed/, data/samples/ | Local CSV, optional intermediates, synthetic demos and challenges |
| notebooks/ | Jupyter exploration with pandas, NumPy, Matplotlib and Seaborn |
| models/ | Scikit-learn pipeline serialized with Joblib and JSON metrics |
| database/ | Local SQLite file created automatically |
| tests/, docs/ | Pytest cases, project report, viva and bilingual code guide |

</details>

## Privacy and responsible use

JobShield AI provides an automated risk assessment based on submitted information. It cannot guarantee that a job offer is genuine or fraudulent. Always verify recruitment offers through official company channels.

The app compares domains offline. Optional registry snapshots and local certificate trust roots are documented in the V4 guide. Neither establishes domain ownership or authorization to issue an offer. Historical English ads may poorly represent current Indian scams, offer letters and multilingual messages. Negations, quotes and formatting can confuse rules. Earnings checks use phrase patterns rather than market data. OCR may misread numbers or skip text. Use trusted files. Uploaded content is processed on the app host. Avoid entering secrets. The local summary contains UTC time, source, warning names, score, category and model details. Feedback and optional redacted reports are stored separately. The app never saves the original upload to history. Local mode is for one trusted user. Anyone with access to that instance can view its history.

<details>
<summary>Deployment and model integrity</summary>

Keep the trusted model, metrics and src/trusted.json together. The hash check detects accidental replacement but cannot protect against malicious edits to the trusted source itself. Never deserialize arbitrary Joblib files.

On [Streamlit Community Cloud](https://share.streamlit.io), connect GitHub, choose Create app, select the repository and main branch, and set app.py as entry point. In Advanced settings select Python 3.11 if offered, then deploy. **Leave JOBSHIELD_LOCAL unset** so persistent history and analytics are disabled. Hosted documents are processed on the remote server. Use synthetic examples for public demos. [Deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

</details>

## Project documentation

- [V4 release notes](docs/V4.md) and [example configuration](.env.example)
- [Project report](docs/PROJECT_REPORT.md) and [English and Hinglish code walkthrough](docs/CODE_EXPLANATION.md)
- [Viva questions](docs/VIVA_QUESTIONS.md) and [interview follow-ups](docs/CROSS_QUESTIONS.md)

<details>
<summary>Earlier verification record and Windows test troubleshooting</summary>

The bundled classifier was fitted on Windows under Python 3.13 with scikit-learn 1.7.2. On Python 3.11.9 the saved pipeline reproduced every reported held-out metric and confusion matrix. Python 3.11 ran all 14 notebook cells and passed the original 231 tests with the local CSV and OCR data present. Streamlit AppTest exercised the home page, seven subpages, sample scan, opt-in history and reruns. The local server started. Tests include extraction from synthetic photos, mixed scanned PDFs, DOCX tables and a PDF above the original 5 MB limit.

If a Windows Store installation cannot access the default pytest temp directory, use a new disposable folder for each run.

```powershell
python -m pytest -q --basetemp=".pytest_cache/run-$(New-Guid)"
```

Create the parent .pytest_cache folder first if necessary. Without the raw CSV, the schema test skips automatically.

</details>

<details>
<summary>Future scope</summary>

Chrome extension, multilingual Hindi and Hinglish NLP, BERT comparisons, expanded OCR languages, FastAPI, live registry integrations, drift monitoring and consent-based feedback for retraining.

</details>
