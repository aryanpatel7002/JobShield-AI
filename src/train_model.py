"""Run from the project root with python -m src.train_model."""
import hashlib
import json
from datetime import datetime, timezone

import joblib
import numpy as np
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

from src.config import SEED, MODEL, METRICS, NGRAMS, ROOT
from src.prepare_data import read_data, prepare
from src.preprocessing import model_text


def split(df):
    # Allocate whole connected groups. Choose folds by size and class balance only.
    def holdout(rows, k):
        y = rows.fraudulent
        folds = StratifiedGroupKFold(k, shuffle=True, random_state=SEED)
        choices = folds.split(rows.text, y, rows.group)
        def imbalance(pair):
            valid = y.iloc[pair[1]]
            return abs(len(valid)/len(y) - 1/k) + 5 * abs(valid.mean() - y.mean())
        a, b = min(choices, key=imbalance)
        return rows.iloc[a], rows.iloc[b]
    dev, test = holdout(df, 5)
    train, val = holdout(dev, 4)
    return train, val, test


def scores(pipe, text):
    if hasattr(pipe, "decision_function"):
        return pipe.decision_function(text)
    return pipe.predict_proba(text)[:, 1]


def evaluate(y, raw, threshold=None):
    p, r, cutoffs = precision_recall_curve(y, raw)
    if threshold is None:
        f = 2*p*r / np.maximum(p+r, 1e-12)
        threshold = float(cutoffs[np.argmax(f[:-1])])
    pred = raw >= threshold
    return dict(threshold=threshold, accuracy=accuracy_score(y, pred),
                precision=precision_score(y, pred, zero_division=0),
                recall=recall_score(y, pred), f1=f1_score(y, pred),
                ap=average_precision_score(y, raw), auc=roc_auc_score(y, raw),
                matrix=confusion_matrix(y, pred).tolist(),
                curve=dict(precision=p.tolist(), recall=r.tolist()))


def train():
    raw = read_data()
    df = prepare(raw)
    train_set, val, test = split(df)
    parts = dict(train=train_set, validation=val, test=test)
    assert sum(x.group.nunique() for x in parts.values()) == df.group.nunique()
    counts = {k: [len(v), int(v.fraudulent.sum())] for k, v in parts.items()}
    print("Rows and fraud counts", counts, flush=True)
    models = {
        "Majority baseline": DummyClassifier(strategy="most_frequent"),
        "Logistic regression": LogisticRegression(class_weight="balanced", max_iter=500, random_state=SEED),
        "Multinomial NB": MultinomialNB(alpha=.1),
        "Linear SVM": LinearSVC(class_weight="balanced", random_state=SEED, max_iter=4000),
    }
    comparison = {}
    best_f1 = -1
    for name, model in models.items():
        pipe = make_pipeline(TfidfVectorizer(preprocessor=model_text, ngram_range=NGRAMS,
                            min_df=3, max_features=50000, sublinear_tf=True), model)
        pipe.fit(train_set.text, train_set.fraudulent)
        raw_scores = scores(pipe, val.text)
        metrics = evaluate(val.fraudulent, raw_scores, .5 if isinstance(model, DummyClassifier) else None)
        comparison[name] = metrics
        print(name, metrics["f1"], flush=True)
        if not isinstance(model, DummyClassifier) and metrics["f1"] > best_f1:
            selected, best, best_f1 = name, pipe, metrics["f1"]
    threshold = comparison[selected]["threshold"]
    final = evaluate(test.fraudulent, scores(best, test.text), threshold)
    result = dict(model=selected, trained=datetime.now(timezone.utc).isoformat(),
                  sklearn=sklearn.__version__, rows=len(raw), retained=len(df),
                  fraudulent=int(raw.fraudulent.sum()), groups=df.group.nunique(),
                  splits=counts, comparison=comparison, test=final, threshold=threshold)
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(best, MODEL, compress=3)
    METRICS.write_text(json.dumps(result, indent=2))
    # Keep this manifest in the trusted source tree, separate from binary artifacts.
    hashes = {file.name: hashlib.sha256(file.read_bytes()).hexdigest() for file in [MODEL, METRICS]}
    (ROOT / "src/trusted.json").write_text(json.dumps(hashes, indent=2))
    print(selected, {k:v for k,v in final.items() if k != "curve"})


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        train()
