"""Persistance SQLite des offres. Upsert qui préserve `status` et `notes`."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable

from scraper.models import JobOffer
from scraper.normalize import to_datetime_now


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    company TEXT NOT NULL,
    title TEXT NOT NULL,
    title_normalized TEXT NOT NULL,
    url TEXT NOT NULL,
    location TEXT,
    posted_at TEXT,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    contact_hr TEXT,
    keywords_matched TEXT,
    score INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'nouveau',
    notes TEXT DEFAULT '',
    description TEXT,
    raw_payload TEXT
);

CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(score DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source);
CREATE INDEX IF NOT EXISTS idx_jobs_posted_at ON jobs(posted_at DESC);
"""


class Storage:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def upsert(self, offers: Iterable[JobOffer]) -> tuple[int, int]:
        """
        Insert ou update. Jamais n'écrase `status` ni `notes`.
        Retourne (inserted, updated).
        """
        inserted, updated = 0, 0
        now = to_datetime_now().isoformat()

        with self._conn() as conn:
            for o in offers:
                existing = conn.execute(
                    "SELECT id, status, notes, first_seen_at FROM jobs WHERE id = ?",
                    (o.id,),
                ).fetchone()

                payload = {
                    "id": o.id,
                    "source": o.source,
                    "company": o.company,
                    "title": o.title,
                    "title_normalized": o.title_normalized,
                    "url": o.url,
                    "location": o.location,
                    "posted_at": o.posted_at.isoformat() if o.posted_at else None,
                    "contact_hr": o.contact_hr,
                    "keywords_matched": json.dumps(o.keywords_matched, ensure_ascii=False),
                    "score": o.score,
                    "description": o.description,
                    "raw_payload": json.dumps(o.raw_payload, ensure_ascii=False, default=str),
                    "last_seen_at": now,
                }

                if existing is None:
                    payload["first_seen_at"] = now
                    payload["status"] = o.status
                    payload["notes"] = o.notes
                    cols = ", ".join(payload.keys())
                    placeholders = ", ".join(f":{k}" for k in payload.keys())
                    conn.execute(f"INSERT INTO jobs ({cols}) VALUES ({placeholders})", payload)
                    inserted += 1
                else:
                    # Update sans toucher status / notes / first_seen_at
                    set_clauses = [f"{k} = :{k}" for k in payload.keys()]
                    conn.execute(
                        f"UPDATE jobs SET {', '.join(set_clauses)} WHERE id = :id",
                        payload,
                    )
                    updated += 1

        return inserted, updated

    def all_for_export(self, min_score: int) -> list[dict]:
        """Lignes à exporter (score ≥ min_score), triées."""
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM jobs
                WHERE score >= ?
                  AND status NOT IN ('ignoré', 'refusé')
                ORDER BY score DESC, posted_at DESC
                """,
                (min_score,),
            ).fetchall()
        return [dict(r) for r in rows]

    def stats(self) -> dict:
        """Compteurs par source / statut / tranche de score."""
        with self._conn() as conn:
            total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            by_source = conn.execute(
                "SELECT source, COUNT(*) c FROM jobs GROUP BY source ORDER BY c DESC"
            ).fetchall()
            by_status = conn.execute(
                "SELECT status, COUNT(*) c FROM jobs GROUP BY status ORDER BY c DESC"
            ).fetchall()
            by_bucket = conn.execute(
                """
                SELECT
                  CASE
                    WHEN score >= 70 THEN '70-100'
                    WHEN score >= 40 THEN '40-69'
                    ELSE '0-39'
                  END AS bucket,
                  COUNT(*) c
                FROM jobs
                GROUP BY bucket
                ORDER BY bucket DESC
                """
            ).fetchall()
        return {
            "total": total,
            "by_source": [dict(r) for r in by_source],
            "by_status": [dict(r) for r in by_status],
            "by_score": [dict(r) for r in by_bucket],
        }


def get_default_db_path() -> Path:
    data_dir = Path(os.environ.get("DATA_DIR", "./data")).resolve()
    return data_dir / "jobs.db"
