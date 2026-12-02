"""Registry layer (A): official lists bulk-downloaded on a schedule, looked up without any LLM call.

Sources
- moh_health_tourism: Turkish Ministry of Health, facilities holding an international health tourism
  authorisation (hospitals, medical centres, private practices, other facilities). Published as four PDFs
  (Excel exports) behind stable pages on shgmturizmdb.saglik.gov.tr; no robots.txt on that host.
- JCI is not downloaded: jointcommission.org answers automated requests with HTTP 403 and its robots.txt
  signals use=reference. Accreditation stays a search-based check in the agent.

CLI: python -m clinicguard.registries refresh | lookup "<name>" [city]
"""
import hashlib
import io
import os
import sqlite3
import sys
import time
from contextlib import contextmanager
from difflib import SequenceMatcher
from pathlib import Path

import httpx

from .store import entity_key

DB_PATH = os.getenv("CLINICGUARD_REGISTRY_DB", "").strip() or str(
    Path(__file__).resolve().parents[1] / "data" / "registries.db")

MOH_BASE = "https://shgmturizmdb.saglik.gov.tr"
MOH_CATEGORIES = {  # stable page that redirects to the current PDF
    "hospital": f"{MOH_BASE}/TR-94834/yetkili-hastaneler.html",
    "medical_center": f"{MOH_BASE}/TR-94835/yetkili-tip-merkezleri.html",
    "private_practice": f"{MOH_BASE}/TR-94836/yetkili-muayenehaneler.html",
    "other": f"{MOH_BASE}/TR-94837/yetkili-diger-saglik-tesisleri.html",
}
MIN_ROWS = {"hospital": 100, "medical_center": 20, "private_practice": 100, "other": 100}
USER_AGENT = "ClinicGuard-registry-refresh/0.1 (weekly; public health tourism lists)"

# words that say what kind of place it is, not which one; dropped before matching
GENERIC = {"ozel", "private", "hastanesi", "hastane", "hospital", "hospitals", "klinik", "klinigi", "clinic",
           "clinics", "tip", "merkezi", "medical", "center", "centre", "muayenehanesi", "muayenehane",
           "saglik", "health", "group", "grubu", "dr", "op", "prof", "doc", "uzm", "dt", "the", "ve", "and",
           "turkey", "turkiye",
           # Polish: legal forms and kinds of facility
           "niepubliczny", "zaklad", "opieki", "zdrowotnej", "nzoz", "zoz", "sp", "z", "o", "spolka", "akcyjna",
           "przychodnia", "szpital", "gabinet", "klinika", "kliniki", "centrum", "medyczne", "medyczny", "lekarska", "lekarski",
           "praktyka", "poland", "polska"}

# Poland: Ministry of Health register of healthcare providers (RPWDL), open data, CC BY 4.0, updated daily
PL_DATASET = "https://dane.gov.pl/pl/dataset/728"
PL_ZIP = ("https://rpwdl2.ezdrowie.gov.pl/api/rpwdl-public-resource/ledgers-zip/initial"
          "?fileTypeInsideZip=CSV&activityType=HEALTHCARE_PROVIDER&activeLedgers=true")
PL_MIN_ROWS = 10_000
PL_ATTRIBUTION = "Source: RPWDL, Ministry of Health of Poland (dane.gov.pl), CC BY 4.0"

SCHEMA = """
CREATE TABLE IF NOT EXISTS registry_entry (
    source        TEXT NOT NULL,
    external_id   TEXT NOT NULL,
    category      TEXT NOT NULL,
    name          TEXT NOT NULL,
    name_key      TEXT NOT NULL,
    city          TEXT,
    facility_type TEXT,
    address       TEXT,
    phone         TEXT,
    url           TEXT NOT NULL,
    fetched_at    REAL NOT NULL,
    PRIMARY KEY (source, external_id)
);
CREATE INDEX IF NOT EXISTS registry_city ON registry_entry (city);
"""


def match_key(name: str) -> str:
    """Distinctive words only: 'Özel Acıbadem Maslak Hastanesi' and 'Acibadem Maslak Hospital' agree."""
    return " ".join(w for w in entity_key(name).split() if w not in GENERIC)


def _clean(cell: str | None) -> str:
    return " ".join((cell or "").split())


def parse_moh_rows(rows: list[list[str | None]], category: str, url: str, fetched_at: float) -> list[dict]:
    """Table rows from one ministry PDF -> registry entries. Header and title rows are skipped."""
    out = []
    for r in rows:
        if not r or len(r) < 6 or not (r[0] or "").strip().isdigit():
            continue
        name, city = _clean(r[2]), _clean(r[1])
        if not name:
            continue
        ext = hashlib.sha1(f"{category}|{entity_key(name)}|{entity_key(city)}".encode()).hexdigest()[:16]
        out.append({"source": "moh_health_tourism", "external_id": ext, "category": category,
                    "name": name, "name_key": match_key(name), "city": city,
                    "facility_type": _clean(r[3]), "address": _clean(r[4]), "phone": _clean(r[5]),
                    "url": url, "fetched_at": fetched_at})
    return out


def pdf_rows(data: bytes) -> list[list[str | None]]:
    import pdfplumber  # imported lazily: only refresh needs it

    rows = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                rows.extend(table)
    return rows


def fetch_moh(category: str, client: httpx.Client) -> bytes:
    r = client.get(MOH_CATEGORIES[category])
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise ValueError(f"{category}: expected a PDF from {MOH_CATEGORIES[category]}, got {r.headers.get('content-type')}")
    return r.content


class Registry:
    def __init__(self, path: str | Path = DB_PATH):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def replace_category(self, source: str, category: str, entries: list[dict]) -> int:
        """Swap one category's rows in a single transaction, so readers never see a half-empty list."""
        with self._conn() as c:
            c.execute("DELETE FROM registry_entry WHERE source=? AND category=?", (source, category))
            c.executemany(
                "INSERT OR REPLACE INTO registry_entry VALUES (:source,:external_id,:category,:name,:name_key,"
                ":city,:facility_type,:address,:phone,:url,:fetched_at)", entries)
            # same name + city listed twice collapses into one row
            return c.execute("SELECT COUNT(*) FROM registry_entry WHERE source=? AND category=?",
                             (source, category)).fetchone()[0]

    def lookup(self, name: str, city: str | None = None, min_score: float = 0.85, limit: int = 5,
               source: str | None = None) -> list[dict]:
        """Entries whose distinctive words match the name. Score 1.0 = same distinctive words (the entry's
        city ignored); a partial overlap or a typo scores 0.85-0.99 and is only a possible match."""
        q = match_key(name)
        if not q:
            return []
        qw = set(q.split())
        city_key = entity_key(city) if city else ""
        hits = []
        with self._conn() as c:
            rows = c.execute("SELECT * FROM registry_entry WHERE source=?", (source,)) if source else \
                c.execute("SELECT * FROM registry_entry")
            for row in rows:
                key = row["name_key"]
                if not key or (city_key and entity_key(row["city"] or "") != city_key):
                    continue
                kw = set(key.split())
                # the entry's own city is not a distinguishing word on either side:
                # 'Acibadem Maslak Hospital Istanbul' == 'Acıbadem Maslak', 'Medipol Istanbul' == 'İstanbul Medipol'
                cw = set(entity_key(row["city"] or "").split())
                qw_c, kw_c = qw - cw, kw - cw
                if qw_c and kw_c:
                    qw_r, kw_r = qw_c, kw_c
                else:
                    qw_r, kw_r = qw, kw
                # all query words in the entry, or an entry of 2+ distinctive words fully named in the query
                # ('Acibadem Maslak Hospital Istanbul' -> 'Acıbadem Maslak'); a lone shared brand word is not enough
                if qw_r <= kw_r or (len(kw_r) >= 2 and kw_r <= qw_r):
                    score = len(qw_r & kw_r) / len(qw_r | kw_r) * 0.15 + 0.85
                else:
                    score = SequenceMatcher(None, q, key).ratio()
                if score >= min_score:
                    hit = {k: row[k] for k in row.keys() if k != "name_key"}
                    hit.update(valid_until=None, score=round(score, 3))
                    hits.append(hit)
        hits.sort(key=lambda h: -h["score"])
        return hits[:limit]

    def counts(self) -> dict[str, int]:
        with self._conn() as c:
            return {f"{s}/{cat}": n for s, cat, n in c.execute(
                "SELECT source, category, COUNT(*) FROM registry_entry GROUP BY source, category")}


def refresh(registry: Registry | None = None, client: httpx.Client | None = None,
            fetch=fetch_moh, to_rows=pdf_rows) -> dict[str, int]:
    """Download every ministry list and replace its rows. A list that fails or parses suspiciously short
    keeps its previous rows, so a format change upstream never wipes the registry."""
    registry = registry or Registry()
    own_client = client is None
    client = client or httpx.Client(follow_redirects=True, timeout=120, headers={"User-Agent": USER_AGENT})
    written = {}
    try:
        for category, url in MOH_CATEGORIES.items():
            try:
                entries = parse_moh_rows(to_rows(fetch(category, client)), category, url, time.time())
            except Exception as e:
                print(f"moh_health_tourism/{category}: kept previous rows ({type(e).__name__}: {e})", file=sys.stderr)
                continue
            if len(entries) < MIN_ROWS[category]:
                print(f"moh_health_tourism/{category}: only {len(entries)} rows parsed, kept previous rows",
                      file=sys.stderr)
                continue
            written[f"moh_health_tourism/{category}"] = registry.replace_category(
                "moh_health_tourism", category, entries)
        if os.getenv("CLINICGUARD_REGISTRY_PL", "1") != "0":
            written.update(refresh_pl(registry, client))
    finally:
        if own_client:
            client.close()
    return written


def _active(value: str | None) -> bool:
    return (value or "NULL").strip() in ("", "NULL")


def parse_pl_zip(data: bytes, fetched_at: float) -> dict[str, list[dict]]:
    """RPWDL ZIP -> active establishments (zaklady.csv) and providers (podmioty.csv)."""
    import csv
    import zipfile

    out = {"pl_establishment": [], "pl_provider": []}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        def rows(name):
            with z.open(name) as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"), delimiter=";")
        for r in rows("zaklady.csv"):
            if _active(r.get("Data zakończenia działalności")) and (r.get("Nazwa") or "").strip():
                out["pl_establishment"].append(_pl_entry(r, "pl_establishment", f"{r.get('ID Księgi')}-{r.get('ID ZOZ')}",
                                                         fetched_at))
        for r in rows("podmioty.csv"):
            if _active(r.get("Data wykreślenia z rejestru")) and _active(r.get("Data zakończenia działalności")) \
                    and (r.get("Nazwa") or "").strip():
                out["pl_provider"].append(_pl_entry(r, "pl_provider", r.get("ID Księgi"), fetched_at))
    return out


def _pl_entry(r: dict, category: str, ext: str | None, fetched_at: float) -> dict:
    name = _clean(r.get("Nazwa"))
    street = " ".join(_clean(r.get(k)) for k in ("Ulica", "Budynek") if _clean(r.get(k)) not in ("", "NULL"))
    return {"source": "pl_rpwdl", "external_id": f"{category}:{ext}", "category": category, "name": name,
            "name_key": match_key(name), "city": _clean(r.get("Miejscowość")).title(),
            "facility_type": "healthcare provider" if category == "pl_provider" else "establishment",
            "address": street, "phone": _clean(r.get("Telefon")).replace("NULL", ""), "url": PL_DATASET,
            "fetched_at": fetched_at}


def refresh_pl(registry: Registry, client: httpx.Client, fetch=None) -> dict[str, int]:
    """Download the Polish register (about 35 MB ZIP) and replace its rows; a short parse keeps old rows."""
    try:
        if fetch is None:
            r = client.get(PL_ZIP)
            r.raise_for_status()
            data = r.content
        else:
            data = fetch()
        parsed = parse_pl_zip(data, time.time())
    except Exception as e:
        print(f"pl_rpwdl: kept previous rows ({type(e).__name__}: {e})", file=sys.stderr)
        return {}
    written = {}
    for category, entries in parsed.items():
        if len(entries) < PL_MIN_ROWS:
            print(f"pl_rpwdl/{category}: only {len(entries)} rows parsed, kept previous rows", file=sys.stderr)
            continue
        written[f"pl_rpwdl/{category}"] = registry.replace_category("pl_rpwdl", category, entries)
    return written


def lookup(name: str, city: str | None = None, source: str | None = None) -> list[dict]:
    return Registry().lookup(name, city, source=source)


def main(argv: list[str]) -> None:
    if argv[:1] == ["refresh"]:
        for k, n in refresh().items():
            print(f"{k}: {n} rows")
        print("total:", Registry().counts())
    elif argv[:1] == ["lookup"] and len(argv) >= 2:
        for h in lookup(argv[1], argv[2] if len(argv) > 2 else None):
            print(f"{h['score']:.2f}  {h['name']} ({h['city']}, {h['facility_type']})  {h['url']}")
    else:
        sys.exit('usage: python -m clinicguard.registries refresh | lookup "<name>" [city]')


if __name__ == "__main__":
    main(sys.argv[1:])
