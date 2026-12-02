"""E2 / G3: printable HTML report is escaped and script-free (offline)."""
import json
from pathlib import Path

from clinicguard.export import report_html
from clinicguard.scoring import score

EVIL = "<script>alert(1)</script>"
REPORT = {"clinic_name": f"Clinic {EVIL}", "procedure": "Rhinoplasty", "summary": f"Summary {EVIL}",
          "questions_to_ask": [f"Ask {EVIL}?"],
          "findings": [
              {"check": "clinic_license", "status": "verified", "detail": f"ok {EVIL}",
               "source_urls": ["https://registry.example/a?x=1&y=\"2\""]},
              {"check": "reviews", "status": "concern", "severity": "low", "detail": "complaints",
               "source_urls": ["javascript:alert(1)"]},
          ]}


def test_report_html_is_escaped_and_script_free():
    out = report_html(REPORT, score(REPORT), location="Istanbul, <b>Turkey</b>")
    assert "<script" not in out.lower()
    assert 'href="javascript' not in out and "[1] javascript:alert(1)" in out  # shown as text, not a link
    assert "&lt;script&gt;" in out and "&lt;b&gt;Turkey&lt;/b&gt;" in out
    assert 'href="https://registry.example/a?x=1&amp;y=&quot;2&quot;"' in out


def test_report_html_shows_score_checks_and_deductions():
    risk = score(REPORT)
    out = report_html(REPORT, risk)
    assert out.startswith("<!doctype html>") and f"{risk['points']}/100" in out
    assert "Ministry licence" in out and "Concern (low)" in out and "not medical advice" in out
    assert "&minus;25 Surgeon credentials: not checked" in out


def test_report_html_renders_the_real_sample():
    sample = Path(__file__).resolve().parents[1] / "clinicguard" / "sample_reports" / "acibadem-maslak-rhinoplasty.json"
    if not sample.exists():
        return
    data = json.loads(sample.read_text(encoding="utf-8"))
    out = report_html(data["report"], data["risk"], data["query"].get("location", ""))
    assert "<script" not in out.lower()
    assert f"{data['risk']['points']}/100" in out and out.count("<tr>") == len(data["report"]["findings"]) + 1
