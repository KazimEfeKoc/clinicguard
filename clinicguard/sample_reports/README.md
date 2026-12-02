Recorded real runs for demo mode (see `clinicguard/samples.py`). One JSON file per run:
`{"query": {...}, "report": {...}, "risk": {...}, "metrics": {...}, "recorded": "YYYY-MM-DD"}`.
Export from `data/clinicguard.db` (`reports` table) or from a `RunResult`; never hand-write findings.
