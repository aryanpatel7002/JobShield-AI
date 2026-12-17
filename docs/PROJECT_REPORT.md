# JobShield AI · Project report

## Abstract

JobShield AI screens recruitment messages using supervised text classification and explicitly weighted language rules. The system processes images, Word documents and text or scanned PDFs, explains both outputs and supports optional local analysis. A linear support vector machine detected 106 of 146 fraud-labeled postings in a grouped test split.

## Introduction and objectives

Students often have little context for evaluating an unfamiliar employer. A request for a fee deserves attention even when a message resembles an ordinary vacancy. The project aims to surface such language, quantify classifier errors and help applicants plan independent checks. It makes no determination of a company's legal status.

## Methodology

The Kaggle source has 17,880 historical job postings. Only 866 carry the fraud label, so predicting ordinary every time would appear about 95% accurate. The notebook examines missing fields, salary coverage, word counts and category distributions. Synthetic Indian examples stay outside training and evaluation.

The preparation stage validates fields and labels. After removing empty descriptions and resolving duplicate texts, 15,870 rows remain. Descriptions are represented as normalized word sets with compact CRC32 token IDs. An inverted index of rare-word prefixes identifies candidate pairs. Jaccard overlap of at least 0.80 connects pairs into groups. Grouped stratification with seed 42 allocates approximately 60%, 20% and 20% to training, validation and testing. Neither job IDs nor labels enter the features.

## Architecture and implementation

The Streamlit interface sends text from the form, Word extraction, PDF extraction or Tesseract OCR to a shared prediction function. A sparse TF-IDF pipeline and contextual regex rules run separately. Each rule supplies evidence, severity, rationale and action. ReportLab produces a downloadable summary. Optional parameterized SQLite operations feed Plotly charts without storing original documents. The README contains the system diagram and reproduction commands.

## Algorithms

TF-IDF weights common and distinctive unigrams and bigrams using training documents only. The vocabulary has a maximum of 50,000 features and a minimum document count of three. Logistic regression learns linear log odds. Multinomial Naive Bayes estimates relative word likelihoods with smoothing. Linear SVM learns a separating margin. The logistic and SVM models use balanced class weights. A majority baseline measures performance without text signals.

Validation selects the largest fraud F1 across thresholds and algorithms. F1 is twice precision times recall divided by their sum. A lower cutoff may detect more fraudulent examples while inconveniencing more legitimate applicants. Each displayed local SVM term equals its actual sparse feature value multiplied by its learned weight. These contributions explain the model direction, independently of rule weights.

## Results

Validation F1 was 0.000 for the majority baseline, 0.685 for logistic regression, 0.533 for Naive Bayes and 0.745 for the SVM. The chosen SVM margin cutoff was −0.26137.

| Actual / predicted | Ordinary | Suspicious |
| --- | ---: | ---: |
| Legitimate | 3,001 | 25 |
| Fraudulent | 40 | 106 |

Precision was 80.92%, recall 72.60% and F1 76.53%. Accuracy was 97.95%, average precision 81.96% and ROC-AUC 96.50%. The missed cases show why users still need independent checks. The heuristic scoring layer has no measured population accuracy.

## Application regression testing

The updated rules and applicant guidance were checked with 52 synthetic Indian recruitment scenarios. Three failures in a 16-message follow-up batch prompted changes to the handling of coordinated denials, employer-paid charges and wallet top-ups. The examples now pass their defined checks. They are development cases, so this cannot be used as an independent estimate of combined accuracy. See [the detailed comparison](INDIAN_OFFER_TESTS.md).

## Limitations and conclusion

The dataset covers historical ads and may omit newer Indian scam patterns. Repeated templates, uneven category sizes, label quality and differences between an offer letter and an advertisement can affect generalization. The grouped split limits similar wording across partitions but cannot detect every semantic duplicate. The system offers interpretable screening and an auditable evaluation, with current regional validation needed before wider use.

## References

- [Shivam Bansal, Real or Fake? Fake Job Posting Prediction](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction)
- [Scikit-learn user guide](https://scikit-learn.org/stable/user_guide.html)
- [Streamlit documentation](https://docs.streamlit.io/)
- [PyMuPDF documentation](https://pymupdf.readthedocs.io/)
- [ReportLab documentation](https://docs.reportlab.com/)
