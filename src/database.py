"""Only store summaries. Keep the database outside version control."""
from contextlib import closing
import sqlite3
import pandas as pd

from src.config import ROOT

DB = ROOT / "database/jobshield.db"


def connect():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB)
    db.execute("""CREATE TABLE IF NOT EXISTS scans (
        id INTEGER PRIMARY KEY, scanned_utc TEXT DEFAULT CURRENT_TIMESTAMP,
        source TEXT, level TEXT, score INTEGER, ml TEXT, indicators TEXT, version TEXT)""")
    return db


def save(source, result):
    names = "|".join(flag["name"] for flag in result["flags"])
    with closing(connect()) as db, db:
        db.execute("INSERT INTO scans(source,level,score,ml,indicators,version) VALUES (?,?,?,?,?,?)",
                   (source, result["level"], result["score"], result["ml"], names, result["version"]))


def history(start="0001-01-01", end="9999-12-31", level="All"):
    with closing(connect()) as db:
        return pd.read_sql_query(
            """SELECT * FROM scans WHERE date(scanned_utc) BETWEEN ? AND ?
               AND (? = 'All' OR level = ?) ORDER BY id DESC""",
            db, params=(str(start), str(end), level, level))


def delete(scan_id):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM scans WHERE id=?", (scan_id,))


def clear():
    with closing(connect()) as db, db:
        db.execute("DELETE FROM scans")
