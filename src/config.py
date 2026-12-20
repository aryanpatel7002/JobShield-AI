from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data/raw/fake_job_postings.csv"
MODEL = ROOT / "models/best_model.joblib"
METRICS = ROOT / "models/metrics.json"
FIELDS = ["title", "company_profile", "description", "requirements", "benefits"]
SEED = 42
NGRAMS = (1, 2)
MEDIUM, HIGH = 30, 60
ML_POINTS = 30
WEIGHTS = dict(
    payment=65,
    credentials=75,
    guarantee=30,
    interview=30,
    income=35,
    urgency=12,
    email=8,
    employer=0,
    channel=10,
    tasks=50,
    pressure=30,
    documents=35,
    identity=45,
    links=30,
    agent=12,
    terms=15,
)
DISCLAIMER = (
    "JobShield AI provides an automated risk assessment based on submitted information. "
    "It cannot guarantee that a job offer is genuine or fraudulent. Always "
    "verify recruitment offers through official company channels."
)


MAX_UPLOAD_MB = 20

APP_VERSION = "V4"
RULE_VERSION = "Rules v4"
RISK_BANDS = ((81, "Critical"), (61, "High"), (41, "Suspicious"), (21, "Mild"), (0, "Low"))
HIGH_MONTHLY_INR = 200000

OCR_SECONDS = 35
OCR_TOTAL_SECONDS = 90
