"""Summaries by default. Storing redacted PDFs requires separate consent. Keep the database outside version control."""

from contextlib import closing
import sqlite3
import pandas as pd

from src.config import ROOT

DB = ROOT / "database/jobshield.db"


def connect():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute(
        """CREATE TABLE IF NOT EXISTS scans (
        id INTEGER PRIMARY KEY, scanned_utc TEXT DEFAULT CURRENT_TIMESTAMP,
        source TEXT, level TEXT, score INTEGER, ml TEXT, indicators TEXT, version TEXT)"""
    )
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA secure_delete=ON")
    db.execute(
        """CREATE TABLE IF NOT EXISTS reports (
        scan_id INTEGER PRIMARY KEY REFERENCES scans(id) ON DELETE CASCADE,
        pdf BLOB NOT NULL)"""
    )
    db.execute(
        """CREATE TABLE IF NOT EXISTS feedback (
        scan_id INTEGER PRIMARY KEY REFERENCES scans(id) ON DELETE CASCADE,
        verdict TEXT NOT NULL, updated TEXT DEFAULT CURRENT_TIMESTAMP)"""
    )
    db.execute("CREATE INDEX IF NOT EXISTS scan_dates ON scans(date(scanned_utc))")
    db.execute(
        """CREATE TABLE IF NOT EXISTS review (
        scan_id INTEGER PRIMARY KEY REFERENCES feedback(scan_id) ON DELETE CASCADE,
        note TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'Pending')"""
    )
    return db


def save(source, result, pdf=None):
    names = "|".join(flag["name"] for flag in result["flags"])
    with closing(connect()) as db, db:
        row = db.execute(
            "INSERT INTO scans(source,level,score,ml,indicators,version) VALUES (?,?,?,?,?,?)",
            (source, result["level"], result["score"], result["ml"], names, result["version"]),
        )

        if pdf:
            db.execute("INSERT INTO reports VALUES (?,?)", (row.lastrowid, pdf))
        return row.lastrowid


FEEDBACK = ["Correct prediction", "False positive", "False negative", "Unsure"]


def feedback(scan_id: int, verdict: str, note: str = ""):
    if len(note) > 500:
        raise ValueError("Use up to 500 characters.")
    if verdict not in FEEDBACK:
        raise ValueError("Unknown feedback choice.")
    with closing(connect()) as db, db:
        db.execute("INSERT OR REPLACE INTO feedback(scan_id,verdict) VALUES (?,?)", (scan_id, verdict))

        db.execute("INSERT INTO review(scan_id,note) VALUES (?,?)", (scan_id, note.strip()))


def review_queue():
    with closing(connect()) as db:
        return pd.read_sql_query(
            """SELECT scan_id,verdict,note,coalesce(state,'Pending') AS state
            FROM feedback LEFT JOIN review USING(scan_id) ORDER BY updated DESC""",
            db,
        )


def review_feedback(scan_id: int, state: str):
    if state not in ("Pending", "Reviewed", "Excluded"):
        raise ValueError("Unknown review state.")
    with closing(connect()) as db, db:
        db.execute(
            """INSERT INTO review(scan_id,note,state) VALUES (?,'',?)
                      ON CONFLICT(scan_id) DO UPDATE SET state=excluded.state""",
            (scan_id, state),
        )


def saved_pdf(scan_id: int):
    with closing(connect()) as db:
        row = db.execute("SELECT pdf FROM reports WHERE scan_id=?", (scan_id,)).fetchone()
        return row[0] if row else None


def history(start="0001-01-01", end="9999-12-31", level="All"):
    with closing(connect()) as db:
        return pd.read_sql_query(
            """SELECT * FROM scans WHERE date(scanned_utc) BETWEEN ? AND ?
               AND (? = 'All' OR level = ?) ORDER BY id DESC""",
            db,
            params=(str(start), str(end), level, level),
        )


def delete(scan_id):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM scans WHERE id=?", (scan_id,))


def clear():
    with closing(connect()) as db, db:
        db.execute("DELETE FROM scans")
