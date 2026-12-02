"""Evidence store: findings per clinic and check, each valid for a check-specific TTL.

A repeat query reuses fresh findings and the agent only investigates the checks that are missing or stale.
"""
import json
import re
import sqlite3
import time
import unicodedata
from contextlib import contextmanager
from pathlib import Path

DAY = 86_400
TTL_DAYS = {"clinic_license": 30, "accreditation": 90, "surgeon_credentials": 90,
            "malpractice_news": 7, "reviews": 14, "pricing": 30, "other": 30}
NOT_FOUND_TTL_DAYS = 3  # a miss may be a transient search failure or a missing surgeon name: retry soon
REQUIRED_CHECKS = ("surgeon_credentials", "clinic_license", "accreditation",
                   "malpractice_news", "reviews", "pricing")
PROCEDURE_SCOPED = {"pricing"}  # evidence that only holds for one procedure

SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    entity_key   TEXT NOT NULL,
    check_name   TEXT NOT NULL,
    scope        TEXT NOT NULL DEFAULT '',
    status       TEXT NOT NULL,
    severity     TEXT,
    detail       TEXT,
    source_urls  TEXT NOT NULL,
    provider     TEXT,
    model        TEXT,
    retrieved_at REAL NOT NULL,
    expires_at   REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS evidence_lookup ON evidence (entity_key, check_name, scope);
CREATE TABLE IF NOT EXISTS usage (
    day  TEXT PRIMARY KEY,
    runs INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reports (
    entity_key  TEXT NOT NULL,
    target      TEXT NOT NULL,
    procedure   TEXT NOT NULL,
    report_json TEXT NOT NULL,
    risk_json   TEXT NOT NULL,
    provider    TEXT,
    model       TEXT,
    created_at  REAL NOT NULL
);
"""


def entity_key(target: str) -> str:
    """Normalise a clinic name so 'Acıbadem  Maslak' and 'acibadem maslak' share evidence."""
    # letters NFKD does not split into base + accent: Turkish dotless i, Polish ł, and a few others
    text = target.translate(str.maketrans({"ı": "i", "İ": "i", "ł": "l", "Ł": "l", "đ": "d", "Đ": "d",
                                           "ø": "o", "Ø": "o", "ß": "ss"}))
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def _scope(check: str, procedure: str) -> str:
    return entity_key(procedure) if check in PROCEDURE_SCOPED else ""


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._mem = sqlite3.connect(":memory:", check_same_thread=False) if self.path == ":memory:" else None
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        """One short-lived connection per operation (safe across Streamlit and benchmark threads)."""
        conn = self._mem or sqlite3.connect(self.path, timeout=10)
        try:
            with conn:  # commit on success, roll back on error
                yield conn
        finally:
            if conn is not self._mem:
                conn.close()

    def fresh_findings(self, target: str, procedure: str, now: float | None = None) -> list[dict]:
        """Unexpired findings for the target (save() keeps one batch per check, so no dedup is needed)."""
        now = time.time() if now is None else now
        key, out = entity_key(target), []
        with self._conn() as c:
            for check in TTL_DAYS:
                rows = c.execute(
                    "SELECT status, severity, detail, source_urls, retrieved_at FROM evidence "
                    "WHERE entity_key=? AND check_name=? AND scope=? AND expires_at>?",
                    (key, check, _scope(check, procedure), now)).fetchall()
                for status, severity, detail, urls, retrieved_at in rows:
                    f = {"check": check, "status": status, "detail": detail or "",
                         "source_urls": json.loads(urls), "retrieved_at": retrieved_at}
                    if severity:
                        f["severity"] = severity
                    out.append(f)
        return out

    def save(self, target: str, procedure: str, report: dict, risk: dict, findings: list[dict],
             provider: str = "", model: str = "", now: float | None = None) -> None:
        """Store newly investigated findings (replacing older rows for those checks) and the full report."""
        now = time.time() if now is None else now
        key = entity_key(target)
        with self._conn() as c:
            checks = {f.get("check") for f in findings if f.get("check") in TTL_DAYS}
            ttl = {}  # one expiry per check batch; a batch with only misses expires sooner
            for check in checks:
                c.execute("DELETE FROM evidence WHERE entity_key=? AND check_name=? AND scope=?",
                          (key, check, _scope(check, procedure)))
                only_misses = all(f.get("status") == "not_found" for f in findings if f.get("check") == check)
                ttl[check] = min(TTL_DAYS[check], NOT_FOUND_TTL_DAYS) if only_misses else TTL_DAYS[check]
            for f in findings:
                check = f.get("check")
                if check not in TTL_DAYS:
                    continue
                c.execute("INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                          (key, check, _scope(check, procedure), f.get("status", "not_found"),
                           f.get("severity"), f.get("detail", ""), json.dumps(f.get("source_urls") or []),
                           provider, model, now, now + ttl[check] * DAY))
            c.execute("INSERT INTO reports VALUES (?,?,?,?,?,?,?,?)",
                      (key, target, procedure, json.dumps(report, ensure_ascii=False),
                       json.dumps(risk), provider, model, now))

    def latest_report(self, target: str, procedure: str | None = None) -> dict | None:
        """Newest report for the target, preferring one for the same procedure."""
        with self._conn() as c:
            row = c.execute("SELECT report_json FROM reports WHERE entity_key=? "
                            "ORDER BY (procedure = ?) DESC, created_at DESC LIMIT 1",
                            (entity_key(target), procedure or "")).fetchone()
        return json.loads(row[0]) if row else None

    def recent_reports(self, procedure: str | None = None, limit: int = 10) -> list[dict]:
        """Newest report per clinic (and procedure, when none is given): the advisor's peers and the
        UI's recent checks."""
        where, args = ("WHERE procedure=? ", [procedure]) if procedure else ("", [])
        group = "entity_key" if procedure else "entity_key, procedure"
        with self._conn() as c:
            rows = c.execute(
                f"SELECT target, procedure, report_json, risk_json, MAX(created_at) FROM reports {where}"
                f"GROUP BY {group} ORDER BY MAX(created_at) DESC LIMIT ?", (*args, limit)).fetchall()
        return [{"target": t, "procedure": p, "report": json.loads(r), "risk": json.loads(k)}
                for t, p, r, k, _ in rows]

    def runs_today(self, day: str | None = None) -> int:
        """Checks that called a model today (UTC): the public deploy's spend cap counts these."""
        day = day or time.strftime("%Y-%m-%d", time.gmtime())
        with self._conn() as c:
            row = c.execute("SELECT runs FROM usage WHERE day=?", (day,)).fetchone()
        return row[0] if row else 0

    def record_run(self, day: str | None = None) -> None:
        day = day or time.strftime("%Y-%m-%d", time.gmtime())
        with self._conn() as c:
            c.execute("INSERT INTO usage (day, runs) VALUES (?, 1) "
                      "ON CONFLICT(day) DO UPDATE SET runs = runs + 1", (day,))
