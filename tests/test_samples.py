"""Offline tests for demo-mode samples and a smoke test of the web UI."""
import json
from pathlib import Path

from clinicguard.samples import as_result, load_samples

SAMPLE = {"query": {"name": "A Clinic", "location": "Istanbul, Turkey", "procedure": "Rhinoplasty"},
          "report": {"clinic_name": "A Clinic", "procedure": "Rhinoplasty", "summary": "s",
                     "findings": [{"check": "clinic_license", "status": "verified", "detail": "listed",
                                   "source_urls": ["https://shgmturizmdb.saglik.gov.tr/TR-94834/x.html"]}]},
          "risk": {"light": "yellow", "points": 75, "reasons": []},
          "metrics": {"latency_s": 140, "cost_usd": 1.9, "prompt_tokens": 1000, "completion_tokens": 10,
                      "grounded_ratio": 1.0, "model": "gpt-5.5"}, "recorded": "2026-12-02"}


def test_load_samples_skips_broken_files(tmp_path):
    (tmp_path / "good.json").write_text(json.dumps(SAMPLE), encoding="utf-8")
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "partial.json").write_text(json.dumps({"report": {}}), encoding="utf-8")
    samples = load_samples(tmp_path)
    assert [s["id"] for s in samples] == ["good"]
    r = as_result(samples[0])
    assert r.risk["points"] == 75 and r.cost_usd == 1.9 and r.model == "gpt-5.5" and r.error is None


def test_ui_landing_example_and_sample(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from clinicguard import config, samples
    (tmp_path / "s.json").write_text(json.dumps(SAMPLE), encoding="utf-8")
    monkeypatch.setattr(samples, "SAMPLES_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    assert not at.exception
    assert any("Is this clinic safe?" in m.value for m in at.markdown)
    next(b for b in at.button if b.key and b.key.startswith("ex-")).click().run()
    assert at.text_input(key="f_name").value == "Acibadem Maslak Hospital"
    at.button(key="sample-s").click().run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "Sample report recorded" in page and "government registry" in page and "saglik.gov.tr" in page
    assert len(at.tabs) == 5  # checks, why, questions, sources, before you book


def test_friendly_errors_and_keyless_advisor(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from clinicguard import config, samples
    (tmp_path / "s.json").write_text(json.dumps(SAMPLE), encoding="utf-8")
    monkeypatch.setattr(samples, "SAMPLES_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    for k in ("BASELINE_API_KEY", "NEBIUS_API_KEY"):
        monkeypatch.setenv(k, "")
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    at.button(key="sample-s").click().run()
    assert not at.exception
    assert any("advisor needs a model key" in i.value for i in at.info)  # no chat box without keys
    assert len(at.chat_input) == 0


def _app(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from clinicguard import config, samples
    monkeypatch.setattr(samples, "SAMPLES_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    return AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30)


def test_shared_link_prefills_form_and_country_note(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.query_params.update(clinic="Memorial Sisli", city="Istanbul", country="Turkey", procedure="Facelift")
    at.run()
    assert not at.exception
    assert at.text_input(key="f_name").value == "Memorial Sisli"
    assert at.selectbox(key="f_procedure").value == "Facelift"
    assert any("Government registry connected" in c.value for c in at.caption)
    at.selectbox(key="f_country").select("Hungary").run()
    assert any("No government registry connected for Hungary" in c.value for c in at.caption)


def test_recent_check_reopens_from_saved_evidence(tmp_path, monkeypatch):
    from clinicguard import agent, config
    from clinicguard.store import Store
    Store(str(tmp_path / "t.db")).save("Old Clinic", "Rhinoplasty", {"summary": "x"},
                                       {"light": "green", "points": 90}, [])
    calls = []
    monkeypatch.setattr(agent, "run", lambda target, procedure, *a, **k: calls.append((target, procedure, k))
                        or agent.RunResult(provider="b", model="m", error="stop"))
    at = _app(tmp_path, monkeypatch).run()
    at.button(key="recent-Old Clinic-Rhinoplasty").click().run()
    assert not at.exception
    assert calls and calls[0][:2] == ("Old Clinic", "Rhinoplasty") and calls[0][2]["use_cache"] is True
