"""Advisor helpers (T4-lite): explain a verdict and compare clinics from stored evidence. No model calls."""
from .scoring import CORE_CHECKS, PENALTY_CONCERN, PENALTY_NOT_FOUND, score
from .store import REQUIRED_CHECKS, Store


def _penalty(f: dict) -> int:
    if f.get("status") == "concern":
        return PENALTY_CONCERN.get(f.get("severity", "medium"), 25)
    if f.get("status") == "not_found":
        return PENALTY_NOT_FOUND.get(f.get("check"), 0)
    return 0


def explain_score(report: dict) -> dict:
    """Why this colour: every point deducted, the finding behind it and its sources, biggest first."""
    risk = score(report)
    findings = report.get("findings", [])
    checked = {f.get("check") for f in findings}
    items = [{"check": c, "status": "not checked", "penalty": PENALTY_NOT_FOUND[c], "detail": "", "source_urls": []}
             for c in sorted(CORE_CHECKS - checked)]
    for f in findings:
        if p := _penalty(f):
            items.append({"check": f.get("check"), "status": f.get("status"), "severity": f.get("severity"),
                          "penalty": p, "detail": f.get("detail", ""), "source_urls": f.get("source_urls") or []})
    items.sort(key=lambda i: -i["penalty"])
    return {"light": risk["light"], "points": risk["points"], "deductions": items,
            "verified": [f for f in findings if f.get("status") == "verified"]}


def _cell(findings: list[dict]) -> str:
    if not findings:
        return "not checked"
    concerns = [f for f in findings if f.get("status") == "concern"]
    if concerns:
        worst = max(concerns, key=lambda f: PENALTY_CONCERN.get(f.get("severity", "medium"), 25))
        return f"concern ({worst.get('severity', 'medium')})"
    return "verified" if any(f.get("status") == "verified" for f in findings) else "not_found"


def compare(targets: list[str], procedure: str, store: Store) -> dict:
    """Side-by-side view of stored, unexpired evidence. Clinics never researched show 'not checked'."""
    rows, scores = {}, {}
    for t in targets:
        fresh = store.fresh_findings(t, procedure)
        rows[t] = {c: _cell([f for f in fresh if f["check"] == c]) for c in REQUIRED_CHECKS}
        scores[t] = score({"findings": fresh}) if fresh else None
    return {"checks": list(REQUIRED_CHECKS), "rows": rows, "scores": scores}
