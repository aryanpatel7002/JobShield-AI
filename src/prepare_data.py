"""Validate the public CSV. No synthetic fallback is used for training."""
import argparse
import io
import urllib.request
import zipfile
from collections import Counter, defaultdict
from zlib import crc32
import re

import pandas as pd

from src.config import CSV, FIELDS
from src.preprocessing import combine, clean

URL = "https://www.kaggle.com/api/v1/datasets/download/shivamb/real-or-fake-fake-jobposting-prediction"


def validate(frame):
    missing = set(FIELDS + ["fraudulent", "job_id", "industry", "employment_type",
                            "required_experience", "salary_range"]) - set(frame)
    if missing:
        raise ValueError(f"Missing columns {sorted(missing)}")
    if set(frame.fraudulent.unique()) != {0, 1}:
        raise ValueError("Expected both labels 0 and 1 with no missing targets.")
    if frame.job_id.isna().any() or frame.job_id.duplicated().any():
        raise ValueError("Missing or repeated job IDs. Check the source CSV.")
    if frame.description.map(clean).eq("").all():
        raise ValueError("No descriptions available.")
    return frame


def read_data(download=False):
    if download and not CSV.exists():
        CSV.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(URL, timeout=120) as response:
                data = zipfile.ZipFile(io.BytesIO(response.read())).read(CSV.name)
            validate(pd.read_csv(io.BytesIO(data)))
            CSV.write_bytes(data)
        except Exception as exc:
            raise SystemExit(f"Download or validation failed ({exc}). See README for manual setup.")
    if not CSV.exists():
        raise SystemExit(f"Place the Kaggle CSV at {CSV} or run python -m src.prepare_data --download")
    return validate(pd.read_csv(CSV))


def groups(descriptions):
    """Join near duplicates using Jaccard similarity of normalized word sets.

    For 80% overlap, two sets must share a word in their first 20% + 1
    when sorted in the same order. Index these prefixes, rare words first.
    """
    sets = []
    counts = Counter()
    for text in descriptions:
        words = re.findall(r"[^\W\d_]+", clean(text))
        tokens = {crc32(w.encode()) for w in words} or {0}
        counts.update(tokens)
        sets.append(tokens)
    index = defaultdict(list)
    parent = list(range(len(sets)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, tokens in enumerate(sets):
        prefix = sorted(tokens, key=lambda t: (counts[t], t))[:len(tokens)//5 + 1]
        candidates = {j for t in prefix for j in index[t]}
        for j in candidates:
            other = sets[j]
            if .8 * len(tokens) <= len(other) <= 1.25 * len(tokens):
                overlap = len(tokens & other)
                if 5 * overlap >= 4 * (len(tokens) + len(other) - overlap):
                    parent[root(i)] = root(j)
        for t in prefix:
            index[t].append(i)
    return [root(i) for i in range(len(sets))]


def prepare(frame):
    df = frame[frame.description.map(clean).ne("")].copy()
    df["text"] = df.apply(combine, axis=1)
    # Exclude ambiguous duplicates instead of keeping a contradictory label.
    consistent = df.groupby("text").fraudulent.transform("nunique").eq(1)
    df = df[consistent].drop_duplicates("text").reset_index(drop=True)
    df["group"] = groups(df.description)
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    data = read_data(parser.parse_args().download)
    print(data.shape, data.fraudulent.value_counts(), data.isna().sum(), sep="\n")
