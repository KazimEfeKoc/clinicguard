"""Advisor (T4): explain a verdict, compare clinics, export a report, and answer follow-up questions.
Only `answer` calls a model, and it reasons over stored, already-grounded evidence: no new search."""
import datetime
import json

from openai import OpenAI

from . import config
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


CHECK_LABELS = {"surgeon_credentials": "Surgeon credentials", "clinic_license": "Ministry licence",
                "accreditation": "International accreditation", "malpractice_news": "Malpractice & news",
                "reviews": "Patient reviews", "pricing": "Price check", "other": "Other"}

ADVISOR_PROMPT = """You are ClinicGuard's advisor. A patient has a safety report on a clinic and asks follow-up \
questions. Rules:
- Use ONLY the report JSON and the list of other checked clinics below. No outside knowledge about clinics, \
surgeons, prices or outcomes.
- When you state a fact from the report, cite its source URL in brackets.
- If the report does not answer the question, say so and suggest what to ask the clinic, or to run a new check.
- You may point to other clinics only from other_checked_clinics, with their score, and explain the difference \
check by check. Never invent clinic or surgeon names.
- Neutral wording, no accusations. This is not medical advice; say so when the question is medical.
- At most 120 words. Answer in the patient's language."""


def advisor_context(report: dict, risk: dict, others: list[dict] | None = None) -> str:
    """Compact context for the advisor model: the report, its score breakdown, other checked clinics."""
    why = explain_score(report)
    peers = [{"clinic": o["target"], "light": o["risk"].get("light"), "points": o["risk"].get("points"),
              "summary": o["report"].get("summary", "")} for o in (others or [])]
    return json.dumps({"report": report, "risk": risk,
                       "deductions": [{k: d[k] for k in ("check", "status", "penalty")} for d in why["deductions"]],
                       "other_checked_clinics": peers}, ensure_ascii=False)


def answer(question: str, report: dict, risk: dict, history: list[dict], provider_name: str,
           others: list[dict] | None = None, client=None) -> str:
    """One advisor turn. No search: it can only reason over what was already verified."""
    prov = config.provider(provider_name)
    if client is None:
        if missing := prov.missing():
            return "The advisor needs these settings in .env: " + ", ".join(missing)
        client = OpenAI(base_url=prov.base_url, api_key=prov.api_key)
    messages = [{"role": "system", "content": ADVISOR_PROMPT},
                {"role": "system", "content": "CONTEXT: " + advisor_context(report, risk, others)},
                *history[-8:], {"role": "user", "content": question}]
    resp = client.chat.completions.create(model=prov.model, messages=messages)
    return resp.choices[0].message.content or ""


def report_markdown(report: dict, risk: dict, location: str = "") -> str:
    """A shareable report the patient can save or send to the clinic."""
    why = explain_score(report)
    lines = [f"# ClinicGuard report: {report.get('clinic_name', '')}",
             f"{location + ' · ' if location else ''}{report.get('procedure', '')} · "
             f"generated {datetime.date.today().isoformat()}", "",
             f"**Verdict: {risk['light'].upper()}, {risk['points']}/100**", "", report.get("summary", ""), "",
             "## Checks", "", "| Check | Result | Detail | Sources |", "|---|---|---|---|"]
    for f in report.get("findings", []):
        sev = f" ({f['severity']})" if f.get("severity") and f.get("status") == "concern" else ""
        srcs = " ".join(f"[{i + 1}]({u})" for i, u in enumerate(f.get("source_urls") or []))
        detail = (f.get("detail") or "").replace("|", "/").replace("\n", " ")
        lines.append(f"| {CHECK_LABELS.get(f.get('check'), f.get('check'))} | {f.get('status')}{sev} | {detail} | {srcs} |")
    lines += ["", "## Why this score", ""]
    lines += [f"- −{d['penalty']} {CHECK_LABELS.get(d['check'], d['check'])}: {d['status']}" for d in why["deductions"]] \
        or ["- No points deducted."]
    if q := report.get("questions_to_ask"):
        lines += ["", "## Ask the clinic", ""] + [f"- {x}" for x in q]
    lines += ["", "_Summary of public sources, not medical advice. ClinicGuard takes no commission from clinics._"]
    return "\n".join(lines)
