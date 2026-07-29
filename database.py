"""
JobTracker — SQLite Persistence Layer
"""

import sqlite3
import os
from datetime import datetime, timezone

import pandas as pd

from config import DB_PATH, DATA_DIR


class JobTrackerDB:
    """Thin wrapper around SQLite for the JobTracker application."""

    def __init__(self, db_path: str = DB_PATH):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.init_db()

    # ──────────────────────────────────────────────────────────────
    # Initialisation
    # ──────────────────────────────────────────────────────────────
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def init_db(self) -> None:
        """Create tables if they don't exist."""
        conn = self._connect()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS companies (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    name      TEXT    NOT NULL,
                    slug      TEXT    NOT NULL,
                    added_at  TEXT    NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS search_profiles (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT NOT NULL,
                    keywords    TEXT,
                    location    TEXT,
                    job_type    TEXT,
                    is_remote   INTEGER DEFAULT 0,
                    hours_old   INTEGER DEFAULT 72,
                    max_results INTEGER DEFAULT 25,
                    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS jobs (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    external_id TEXT,
                    title       TEXT    NOT NULL,
                    company     TEXT,
                    location    TEXT,
                    job_url     TEXT    UNIQUE,
                    date_posted TEXT,
                    description TEXT,
                    site        TEXT,
                    job_type    TEXT,
                    is_remote   INTEGER DEFAULT 0,
                    salary      TEXT,
                    scraped_at  TEXT    NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS job_status (
                    job_id     INTEGER PRIMARY KEY REFERENCES jobs(id),
                    status     TEXT    NOT NULL DEFAULT 'new',
                    updated_at TEXT    NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS scrape_log (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp         TEXT    NOT NULL DEFAULT (datetime('now')),
                    companies_scraped INTEGER DEFAULT 0,
                    jobs_found        INTEGER DEFAULT 0,
                    errors            TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_jobs_company  ON jobs(company);
                CREATE INDEX IF NOT EXISTS idx_jobs_scraped   ON jobs(scraped_at);
                CREATE INDEX IF NOT EXISTS idx_status_status  ON job_status(status);
            """)
            # Migration: add is_remote column to existing databases
            try:
                conn.execute("ALTER TABLE jobs ADD COLUMN is_remote INTEGER DEFAULT 0")
            except sqlite3.OperationalError:
                pass  # Column already exists
            conn.commit()
        finally:
            conn.close()

    # ──────────────────────────────────────────────────────────────
    # Companies CRUD
    # ──────────────────────────────────────────────────────────────
    def add_company(self, name: str) -> int:
        """Add a target company. Returns the new row id."""
        slug = name.strip().lower().replace(" ", "-")
        conn = self._connect()
        try:
            cur = conn.execute(
                "INSERT INTO companies (name, slug) VALUES (?, ?)",
                (name.strip(), slug),
            )
            conn.commit()
            return cur.lastrowid  # type: ignore[return-value]
        finally:
            conn.close()

    def remove_company(self, company_id: int) -> None:
        conn = self._connect()
        try:
            conn.execute("DELETE FROM companies WHERE id = ?", (company_id,))
            conn.commit()
        finally:
            conn.close()

    def get_companies(self) -> list[dict]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT id, name, slug, added_at FROM companies ORDER BY name"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ──────────────────────────────────────────────────────────────
    # Jobs — upsert & query
    # ──────────────────────────────────────────────────────────────
    def upsert_jobs(self, df: pd.DataFrame) -> int:
        """Insert jobs from a DataFrame, skipping duplicates by job_url.
        Returns number of new rows inserted."""
        if df.empty:
            return 0

        required_cols = ["title", "job_url"]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"DataFrame missing required column: {col}")

        conn = self._connect()
        inserted = 0
        try:
            for _, row in df.iterrows():
                job_url = str(row.get("job_url", "")).strip()
                if not job_url:
                    continue

                # Check for duplicate
                existing = conn.execute(
                    "SELECT id FROM jobs WHERE job_url = ?", (job_url,)
                ).fetchone()
                if existing:
                    continue

                # Build salary string
                salary_parts = []
                if pd.notna(row.get("min_amount")):
                    salary_parts.append(str(int(row["min_amount"])))
                if pd.notna(row.get("max_amount")):
                    salary_parts.append(str(int(row["max_amount"])))
                salary = " - ".join(salary_parts) if salary_parts else None

                # Helper to safely convert to string, treating NaN/None as None
                def safe_str(val):
                    if val is None or (isinstance(val, float) and pd.isna(val)):
                        return None
                    s = str(val)
                    if s in ("None", "nan", "NaT", ""):
                        return None
                    return s

                # Determine is_remote flag
                is_remote_val = 0
                if pd.notna(row.get("is_remote")):
                    is_remote_val = 1 if row["is_remote"] else 0

                cur = conn.execute(
                    """INSERT INTO jobs
                       (external_id, title, company, location, job_url,
                        date_posted, description, site, job_type, is_remote, salary)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        safe_str(row.get("id")),
                        safe_str(row.get("title")) or "",
                        safe_str(row.get("company")),
                        safe_str(row.get("location")),
                        job_url,
                        safe_str(row.get("date_posted")),
                        safe_str(row.get("description")),
                        safe_str(row.get("site")),
                        safe_str(row.get("job_type")),
                        is_remote_val,
                        salary,
                    ),
                )
                # Create initial status
                conn.execute(
                    "INSERT INTO job_status (job_id, status) VALUES (?, 'new')",
                    (cur.lastrowid,),
                )
                inserted += 1

            conn.commit()
        finally:
            conn.close()
        return inserted

    def get_jobs(
        self,
        status: str | None = None,
        exclude_status: str | None = None,
        company: str | None = None,
        search: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        limit: int = 500,
    ) -> pd.DataFrame:
        """Return jobs as a DataFrame with optional filters."""
        query = """
            SELECT j.id, j.title, j.company, j.location, j.job_url,
                   j.date_posted, j.description, j.site, j.job_type,
                   j.is_remote, j.salary, j.scraped_at,
                   COALESCE(js.status, 'new') AS status
            FROM jobs j
            LEFT JOIN job_status js ON j.id = js.job_id
            WHERE 1=1
        """
        params: list = []

        if status:
            query += " AND js.status = ?"
            params.append(status)
        if exclude_status:
            query += " AND (js.status IS NULL OR js.status != ?)"
            params.append(exclude_status)
        if company:
            query += " AND LOWER(j.company) LIKE ?"
            params.append(f"%{company.lower()}%")
        if search:
            query += " AND (LOWER(j.title) LIKE ? OR LOWER(j.description) LIKE ?)"
            params.extend([f"%{search.lower()}%"] * 2)
        if date_from:
            query += " AND j.scraped_at >= ?"
            params.append(date_from)
        if date_to:
            query += " AND j.scraped_at <= ?"
            params.append(date_to)

        query += " ORDER BY j.scraped_at DESC LIMIT ?"
        params.append(limit)

        conn = self._connect()
        try:
            df = pd.read_sql_query(query, conn, params=params)
            return df
        finally:
            conn.close()

    def update_job_status(self, job_id: int, status: str) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """INSERT INTO job_status (job_id, status, updated_at)
                   VALUES (?, ?, datetime('now'))
                   ON CONFLICT(job_id) DO UPDATE SET
                       status = excluded.status,
                       updated_at = excluded.updated_at""",
                (job_id, status),
            )
            conn.commit()
        finally:
            conn.close()

    def update_jobs_status_batch(self, job_ids: list[int], status: str) -> None:
        conn = self._connect()
        try:
            for jid in job_ids:
                conn.execute(
                    """INSERT INTO job_status (job_id, status, updated_at)
                       VALUES (?, ?, datetime('now'))
                       ON CONFLICT(job_id) DO UPDATE SET
                           status = excluded.status,
                           updated_at = excluded.updated_at""",
                    (jid, status),
                )
            conn.commit()
        finally:
            conn.close()

    # ──────────────────────────────────────────────────────────────
    # Stats / KPIs
    # ──────────────────────────────────────────────────────────────
    def get_stats(self) -> dict:
        conn = self._connect()
        try:
            total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            today = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE DATE(scraped_at) = DATE('now')"
            ).fetchone()[0]
            companies = conn.execute(
                "SELECT COUNT(*) FROM companies"
            ).fetchone()[0]
            applied = conn.execute(
                "SELECT COUNT(*) FROM job_status WHERE status = 'applied'"
            ).fetchone()[0]
            saved = conn.execute(
                "SELECT COUNT(*) FROM job_status WHERE status = 'saved'"
            ).fetchone()[0]
            last_scrape = conn.execute(
                "SELECT MAX(timestamp) FROM scrape_log"
            ).fetchone()[0]

            return {
                "total_jobs": total,
                "new_today": today,
                "companies_tracked": companies,
                "applied": applied,
                "saved": saved,
                "last_scrape": last_scrape or "Nunca",
            }
        finally:
            conn.close()

    # ──────────────────────────────────────────────────────────────
    # Scrape Log
    # ──────────────────────────────────────────────────────────────
    def log_scrape(
        self, companies_scraped: int, jobs_found: int, errors: str | None = None
    ) -> None:
        conn = self._connect()
        try:
            conn.execute(
                """INSERT INTO scrape_log (companies_scraped, jobs_found, errors)
                   VALUES (?, ?, ?)""",
                (companies_scraped, jobs_found, errors),
            )
            conn.commit()
        finally:
            conn.close()

    def get_scrape_logs(self, limit: int = 20) -> list[dict]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM scrape_log ORDER BY timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # ──────────────────────────────────────────────────────────────
    # Search Profiles
    # ──────────────────────────────────────────────────────────────
    def save_search_profile(
        self, name: str, keywords: str, location: str,
        job_type: str | None, is_remote: bool, hours_old: int, max_results: int
    ) -> int:
        conn = self._connect()
        try:
            cur = conn.execute(
                """INSERT INTO search_profiles
                   (name, keywords, location, job_type, is_remote, hours_old, max_results)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (name, keywords, location, job_type, int(is_remote), hours_old, max_results),
            )
            conn.commit()
            return cur.lastrowid  # type: ignore[return-value]
        finally:
            conn.close()

    def get_search_profiles(self) -> list[dict]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM search_profiles ORDER BY created_at DESC"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def delete_search_profile(self, profile_id: int) -> None:
        conn = self._connect()
        try:
            conn.execute("DELETE FROM search_profiles WHERE id = ?", (profile_id,))
            conn.commit()
        finally:
            conn.close()
