"""Reproduce the grouped audit without changing production artifacts."""

import json, hashlib
from src.config import CSV
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import auc, precision_recall_curve
from scipy.sparse import hstack, csr_matrix
from threadpoolctl import threadpool_limits
from src.train_model import split, scores, evaluate
from src.predict import load_model
from src.prepare_data import prepare, read_data
from src.config import SEED, WEIGHTS, ROOT
from src.risk_engine import indicators, grouped


def summary(y, raw, threshold=None):
    m = evaluate(y, raw, threshold)
    m.pop("curve")
    (tn, fp), (fn, tp) = m["matrix"]
    precision, recall, _ = precision_recall_curve(y, raw)
    return dict(m, fpr=fp / (fp + tn), fnr=fn / (tp + fn), pr_auc=auc(recall, precision))


def signals(rows):
    keys = list(WEIGHTS)
    return np.array(
        [
            [int(key in hits) for key in keys]
            for hits in (
                {f["key"] for f in grouped(indicators(t)) if f["points"]} for t in rows.description
            )
        ]
    )


def audit():
    train, val, test = split(prepare(read_data()))
    assert not (
        set(train.group) & set(val.group)
        or set(test.group) & set(val.group)
        or set(test.group) & set(train.group)
    )
    pipe, meta = load_model()
    results = {"held_out": summary(test.fraudulent, scores(pipe, test.text), meta["threshold"])}
    assert results["held_out"]["matrix"] == meta["test"]["matrix"]
    print(results, flush=True)
    flags = signals(val)
    ml = scores(pipe, val.text) >= meta["threshold"]
    # Validate possible weights for auxiliary rule points. These are screening
    # alerts on descriptions, independent of the application's abstention gate.
    for weight in [0, 10, 20, 30]:
        points = flags @ np.array(list(WEIGHTS.values())) + weight * ml
        results[f"validation_alert_{weight}"] = summary(val.fraudulent, points.clip(0, 100), 30)
    print("Validation complete", flush=True)
    chars = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 4),
        min_df=6,
        max_features=30000,
        sublinear_tf=True,
        dtype=np.float32,
    )

    def features(rows, extra, fit=False):
        text = rows.text.str.slice(0, 1600)
        c = chars.fit_transform(text) if fit else chars.transform(text)
        return hstack([pipe[0].transform(rows.text), c, csr_matrix(extra) * 0.15], format="csr")

    train_flags = signals(train)
    results.update(
        dataset_sha256=hashlib.sha256(CSV.read_bytes()).hexdigest(),
        trained=meta["trained"],
        model=meta["model"],
        preprocessing="V3 word pipeline",
    )
    for estimator in (
        RandomForestClassifier(n_estimators=120, class_weight="balanced", random_state=SEED),
        GradientBoostingClassifier(random_state=SEED),
    ):
        estimator.fit(train_flags, train.fraudulent)
        results[type(estimator).__name__] = summary(val.fraudulent, estimator.predict_proba(flags)[:, 1])
    x = features(train, train_flags, True)
    candidate = LinearSVC(class_weight="balanced", random_state=SEED, max_iter=4000)
    candidate.fit(x, train.fraudulent)
    results["validation_augmented"] = summary(
        val.fraudulent, candidate.decision_function(features(val, flags))
    )
    print(results["validation_augmented"], flush=True)
    (ROOT / "docs/v4_metrics.json").write_text(json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        audit()
