"""The real API (server/main.py) with a fake agent, for trying the web UI without spending money.

    python tools/fake_api.py        # http://127.0.0.1:8000, then: cd web && npm run dev

A check streams a few steps over about 6 seconds and returns the recorded sample report. A surgeon named
"Twin" returns two same-name candidates, so the picker can be tried.
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

from clinicguard import agent, surgeons  # noqa: E402
from clinicguard.samples import as_result, load_samples  # noqa: E402
from server import main  # noqa: E402

SAMPLE = load_samples()[0]


def fake_run(target, procedure, provider_name="nebius", on_event=None, **kw):
    for msg in ("Government registry: no exact match", "Searching: clinic licence", "Searching: complaints",
                "Reading: 2 pages", "Grounding check", "Report accepted"):
        time.sleep(1)
        on_event(msg)
    result = as_result(SAMPLE)
    result.report = {**result.report, "clinic_name": target}
    return result


def fake_candidates(clinic, surgeon, location, provider_name, **kw):
    if "twin" not in surgeon.lower():
        return []
    return [{"name": "Twin Example", "title": "Op. Dr.", "specialty": "Plastic surgery", "where": clinic,
             "url": "https://example.org/doctors/twin-1"},
            {"name": "Twin Example", "title": "Prof. Dr.", "specialty": "ENT", "where": clinic,
             "url": "https://example.org/doctors/twin-2"}]


agent.run = fake_run
surgeons.find_candidates = fake_candidates
main.report_i18n.translate_report = lambda report, *a, **k: report

if __name__ == "__main__":
    uvicorn.run(main.app, host="127.0.0.1", port=8000)
