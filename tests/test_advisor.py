"""Offline tests for the advisor helpers."""
from clinicguard.advisor import compare, explain_score
from clinicguard.store import Store

URL = "https://registry.example/x"


def test_explain_lists_deductions_biggest_first_with_sources():
    report = {"findings": [
        {"check": "clinic_license", "status": "verified", "detail": "ok", "source_urls": [URL]},
        {"check": "reviews", "status": "concern", "severity": "low", "detail": "23 complaints", "source_urls": [URL]},
        {"check": "accreditation", "status": "not_found", "detail": "", "source_urls": []}]}
    e = explain_score(report)
    assert (e["light"], e["points"]) == ("yellow", 55)  # 100 - 25 (surgeon not checked) - 10 - 10
    assert [(d["check"], d["penalty"]) for d in e["deductions"]] == [
        ("surgeon_credentials", 25), ("reviews", 10), ("accreditation", 10)]
    assert e["deductions"][1]["source_urls"] == [URL] and len(e["verified"]) == 1
    assert 100 - sum(d["penalty"] for d in e["deductions"]) == e["points"]


def test_compare_reads_store_and_marks_unknown_clinics(tmp_path):
    store = Store(tmp_path / "s.db")
    store.save("A Clinic", "Rhinoplasty", {}, {}, [
        {"check": "clinic_license", "status": "verified", "source_urls": [URL]},
        {"check": "reviews", "status": "concern", "severity": "high", "source_urls": [URL]},
        {"check": "reviews", "status": "concern", "severity": "low", "source_urls": [URL]}])
    c = compare(["a clinic", "Never Seen"], "Rhinoplasty", store)
    assert c["rows"]["a clinic"]["clinic_license"] == "verified"
    assert c["rows"]["a clinic"]["reviews"] == "concern (high)"
    assert c["rows"]["Never Seen"]["clinic_license"] == "not checked" and c["scores"]["Never Seen"] is None
    assert c["scores"]["a clinic"]["light"] == "red"


from types import SimpleNamespace as NS

from clinicguard.advisor import answer, report_markdown

REPORT = {"clinic_name": "A Clinic", "procedure": "Rhinoplasty", "summary": "s",
          "findings": [{"check": "clinic_license", "status": "verified", "detail": "on the ministry list",
                        "source_urls": [URL]}], "questions_to_ask": ["Who operates?"]}
RISK = {"light": "yellow", "points": 75, "reasons": []}


def test_report_markdown_has_verdict_sources_and_questions():
    md = report_markdown(REPORT, RISK, "Istanbul, Turkey")
    assert "YELLOW, 75/100" in md and f"[1]({URL})" in md and "Who operates?" in md and "Istanbul, Turkey" in md


def test_advisor_answers_from_report_context_only():
    seen = {}

    def create(**kw):
        seen.update(kw)
        return NS(choices=[NS(message=NS(content="Licence verified [" + URL + "]."))])

    client = NS(chat=NS(completions=NS(create=create)))
    others = [{"target": "B Clinic", "report": {"summary": "b"}, "risk": {"light": "green", "points": 90}}]
    reply = answer("Is it licensed?", REPORT, RISK, [], "baseline", others=others, client=client)
    assert URL in reply
    ctx = seen["messages"][1]["content"]
    assert "on the ministry list" in ctx and "B Clinic" in ctx and "tools" not in seen  # no search tools


def test_recent_reports_lists_newest_per_clinic(tmp_path):
    store = Store(tmp_path / "s.db")
    store.save("A", "Rhinoplasty", {"summary": "old"}, {"light": "red"}, [], now=1)
    store.save("A", "Rhinoplasty", {"summary": "new"}, {"light": "green"}, [], now=2)
    store.save("B", "Hair transplant", {"summary": "b"}, {}, [], now=3)
    recent = store.recent_reports("Rhinoplasty")
    assert [(r["target"], r["report"]["summary"]) for r in recent] == [("A", "new")]


def test_advisor_answers_in_the_ui_language():
    seen = {}

    def create(**kw):
        seen.update(kw)
        return NS(choices=[NS(message=NS(content="Ruhsat doğrulandı."))])

    client = NS(chat=NS(completions=NS(create=create)))
    answer("Ruhsatı var mı?", REPORT, RISK, [], "baseline", client=client, lang="tr")
    system = " ".join(m["content"] for m in seen["messages"] if m["role"] == "system")
    assert "answer in Turkish" in system
    answer("Is it licensed?", REPORT, RISK, [], "baseline", client=client)
    assert not any("answer in" in m["content"] for m in seen["messages"] if m["role"] == "system")
