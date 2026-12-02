"""E1: advisor follow-up chips and the URL post-filter (offline)."""
from types import SimpleNamespace as NS

from clinicguard import advisor
from clinicguard.scoring import score

GOOD = "https://registry.example/licence"
REPORT = {"findings": [
    {"check": "clinic_license", "status": "verified", "detail": "d", "source_urls": [GOOD]},
    {"check": "reviews", "status": "concern", "severity": "low", "detail": "d", "source_urls": [GOOD]},
    {"check": "malpractice_news", "status": "not_found", "detail": "d", "source_urls": []},
]}


def test_unknown_urls_are_removed_and_known_ones_kept():
    text = (f"Licensed [{GOOD}/]. Also see (https://made-up.example/page) and "
            "https://other.example, which says more.")
    out = advisor.strip_unknown_urls(text, REPORT)
    assert GOOD in out and "made-up.example" not in out and "other.example" not in out
    assert "()" not in out and "[]" not in out


def test_suggest_questions_follow_the_deductions():
    risk = score(REPORT)
    qs = advisor.suggest_questions(REPORT, risk)
    assert 1 <= len(qs) <= 3 and len(set(qs)) == len(qs)
    assert qs[0] == f"Why is this {risk['light']}?"
    assert "Which checks on the surgeon could not be confirmed?" in qs  # surgeon not checked: -25


def test_suggest_questions_for_a_clean_report():
    clean = {"findings": [{"check": c, "status": "verified", "detail": "d", "source_urls": [GOOD]}
                          for c in ("surgeon_credentials", "clinic_license")]}
    assert advisor.suggest_questions(clean, score(clean)) == ["What should I ask the clinic before booking?"]


def test_answer_applies_the_filter():
    msg = NS(content=f"See {GOOD} and https://evil.example/x")
    client = NS(chat=NS(completions=NS(create=lambda **kw: NS(choices=[NS(message=msg)]))))
    out = advisor.answer("q", REPORT, score(REPORT), [], "baseline", client=client)
    assert GOOD in out and "evil.example" not in out
