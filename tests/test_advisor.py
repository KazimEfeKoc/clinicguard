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
