import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(os.getenv("JOB_COMMAND_CENTER_DB", "jobs.db"))

def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
          id INTEGER PRIMARY KEY AUTOINCREMENT, fingerprint TEXT NOT NULL UNIQUE,
          title TEXT NOT NULL, company TEXT NOT NULL, location TEXT NOT NULL,
          url TEXT, description TEXT, source TEXT,
          suitability_score INTEGER NOT NULL DEFAULT 0, keyword_score INTEGER NOT NULL DEFAULT 0,
          title_score INTEGER NOT NULL DEFAULT 0, domain_score INTEGER NOT NULL DEFAULT 0,
          leadership_score INTEGER NOT NULL DEFAULT 0, operations_analytics_score INTEGER NOT NULL DEFAULT 0,
          evidence_score INTEGER NOT NULL DEFAULT 0, eligibility TEXT NOT NULL DEFAULT 'Unknown',
          salary_fit TEXT NOT NULL DEFAULT 'Undisclosed', decision TEXT NOT NULL DEFAULT 'Review',
          assessment_reasons TEXT, status TEXT NOT NULL DEFAULT 'Saved',
          first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, applied_date TEXT,
          follow_up_date TEXT, notes TEXT DEFAULT ''
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS job_notes (
          id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL,
          note TEXT NOT NULL, created_at TEXT NOT NULL,
          FOREIGN KEY(job_id) REFERENCES jobs(id))""")

def _fingerprint(job):
    raw = "|".join([(job.get("title") or "").strip().lower(),
        (job.get("company") or job.get("company_name") or "").strip().lower(),
        (job.get("location") or "").strip().lower(),
        (job.get("link") or job.get("job_apply_link") or "").strip().lower()])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

FIELDS = ["title","company","location","url","description","source","suitability_score",
          "keyword_score","title_score","domain_score","leadership_score",
          "operations_analytics_score","evidence_score","eligibility","salary_fit",
          "decision","assessment_reasons"]

def _decision(score, salary_fit, eligibility):
    if eligibility == "Fail":
        return "Skip"
    if eligibility == "Pass" and score >= 75 and salary_fit != "Below target":
        return "Apply"
    if score >= 55:
        return "Review"
    return "Skip"

def upsert_jobs(jobs, source="Unknown"):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    added = 0
    with _connect() as conn:
        for job in jobs:
            row = {
                "title": job.get("title") or "Untitled role",
                "company": job.get("company") or job.get("company_name") or "Unknown",
                "location": job.get("location") or "Unspecified",
                "url": job.get("link") or job.get("job_apply_link") or job.get("job_google_link") or "",
                "description": job.get("description") or "", "source": source,
            }
            for field in FIELDS[6:]:
                row[field] = job.get(field, 0 if field.endswith("_score") else "")
            fp = _fingerprint(job)
            existing = conn.execute("SELECT id,eligibility,status,notes FROM jobs WHERE fingerprint=?", (fp,)).fetchone()
            if existing:
                row["eligibility"] = existing["eligibility"]
                row["decision"] = _decision(row["suitability_score"], row["salary_fit"], existing["eligibility"])
                cols = [f for f in FIELDS if f not in ("source", "eligibility")]
                conn.execute("UPDATE jobs SET " + ",".join(f"{f}=?" for f in cols) +
                    ",eligibility=?,last_seen=?,status=?,notes=? WHERE fingerprint=?",
                    (*[row[f] for f in cols], row["eligibility"], now, existing["status"], existing["notes"] or "", fp))
            else:
                conn.execute("INSERT INTO jobs (fingerprint," + ",".join(FIELDS) +
                    ",first_seen,last_seen) VALUES (" + ",".join("?" for _ in range(len(FIELDS)+3)) + ")",
                    (fp, *[row[f] for f in FIELDS], now, now))
                added += 1
    return added

def get_jobs():
    with _connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM jobs ORDER BY suitability_score DESC,last_seen DESC").fetchall()]

def update_job_status(job_id, status):
    allowed = ["Saved", "To Review", "Applied", "Interview", "Rejected", "Offer", "Withdrawn"]
    if status not in allowed:
        raise ValueError("Invalid application status.")
    with _connect() as conn:
        conn.execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))

def add_note(job_id, note):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _connect() as conn:
        conn.execute("INSERT INTO job_notes(job_id,note,created_at) VALUES(?,?,?)", (job_id,note,now))
        row = conn.execute("SELECT notes FROM jobs WHERE id=?", (job_id,)).fetchone()
        previous = row["notes"] if row else ""
        conn.execute("UPDATE jobs SET notes=? WHERE id=?", ((previous + "\n" + f"[{now}] {note}").strip(), job_id))

def update_eligibility(job_id, eligibility):
    if eligibility not in ("Unknown","Pass","Fail"):
        raise ValueError("Eligibility must be Unknown, Pass, or Fail.")
    with _connect() as conn:
        row = conn.execute("SELECT suitability_score,salary_fit FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            return
        decision = _decision(row["suitability_score"], row["salary_fit"], eligibility)
        conn.execute("UPDATE jobs SET eligibility=?,decision=? WHERE id=?", (eligibility,decision,job_id))
