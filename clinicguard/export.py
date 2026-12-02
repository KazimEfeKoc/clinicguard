"""Printable report: one self-contained HTML file (inline CSS, no JavaScript) the patient can save, print
to PDF, or send to the clinic. Every piece of report text is escaped; only http(s) links become links."""
import datetime
import html
from urllib.parse import urlparse

from .advisor import CHECK_LABELS, explain_score

LIGHT = {"green": ("#1a7f4b", "Low risk on the checks we could run"),
         "yellow": ("#b7791f", "Some key evidence is missing: ask the clinic before booking"),
         "red": ("#c53030", "Serious concerns found: review the sources carefully")}
STATUS = {"verified": "Verified", "not_found": "Not found", "concern": "Concern"}

CSS = """
body { font-family: -apple-system, 'Segoe UI', Roboto, Arial, sans-serif; color: #1c2733; max-width: 820px;
  margin: 2rem auto; padding: 0 1rem; line-height: 1.45; }
header { border-radius: 12px; color: #fff; padding: 1.1rem 1.3rem; }
header h1 { margin: 0 0 .25rem; font-size: 1.45rem; }
header p { margin: 0; opacity: .95; }
.score { font-size: 2rem; font-weight: 700; float: right; margin-left: 1rem; }
.summary { background: #f6f8fa; border-left: 4px solid #1f5f8b; padding: .7rem 1rem; margin: 1rem 0; }
table { width: 100%; border-collapse: collapse; margin: .5rem 0 1rem; font-size: .92rem; }
th, td { text-align: left; vertical-align: top; padding: .45rem .5rem; border-bottom: 1px solid #dde3ea; }
th { background: #eef2f6; }
.concern { color: #c53030; font-weight: 600; } .verified { color: #1a7f4b; font-weight: 600; }
.not_found { color: #5b6778; font-weight: 600; }
a { color: #1f5f8b; word-break: break-all; }
footer { color: #5b6778; font-size: .82rem; border-top: 1px solid #dde3ea; margin-top: 1.5rem; padding-top: .6rem; }
@media print { body { margin: 0; } header { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  a { color: #1c2733; } }
"""


def _e(value) -> str:
    return html.escape(str(value if value is not None else ""))


def _link(url: str, n: int) -> str:
    """Only http(s) URLs become links; anything else is shown as escaped text."""
    if urlparse(str(url)).scheme in ("http", "https"):
        return f'<a href="{_e(url)}" rel="noopener noreferrer">[{n}] {_e(urlparse(url).netloc)}</a>'
    return f"[{n}] {_e(url)}"


def report_html(report: dict, risk: dict, location: str = "") -> str:
    """Self-contained printable HTML for one ClinicGuard report."""
    colour, verdict_text = LIGHT.get(risk.get("light"), ("#5b6778", ""))
    why = explain_score(report)
    meta = " · ".join(x for x in (location, report.get("procedure", ""),
                                  f"generated {datetime.date.today().isoformat()}") if x)

    rows = []
    for f in report.get("findings", []):
        status = f.get("status", "")
        label = STATUS.get(status, status) + (f" ({f['severity']})" if status == "concern" and f.get("severity") else "")
        sources = "<br>".join(_link(u, i + 1) for i, u in enumerate(f.get("source_urls") or [])) or "none"
        rows.append(f"<tr><td>{_e(CHECK_LABELS.get(f.get('check'), f.get('check')))}</td>"
                    f'<td class="{_e(status)}">{_e(label)}</td><td>{_e(f.get("detail"))}</td><td>{sources}</td></tr>')

    deductions = "".join(f"<li>&minus;{_e(d['penalty'])} {_e(CHECK_LABELS.get(d['check'], d['check']))}: "
                         f"{_e(d['status'])}</li>" for d in why["deductions"]) or "<li>No points deducted.</li>"
    questions = "".join(f"<li>{_e(q)}</li>" for q in report.get("questions_to_ask") or [])

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ClinicGuard report: {_e(report.get('clinic_name'))}</title><style>{CSS}</style></head>
<body>
<header style="background:{colour}"><div class="score">{_e(risk.get('points'))}/100</div>
<h1>{_e(report.get('clinic_name'))}</h1><p>{_e(verdict_text)}</p><p>{_e(meta)}</p></header>
{f'<div class="summary">{_e(report.get("summary"))}</div>' if report.get("summary") else ""}
<h2>Checks</h2>
<table><thead><tr><th>Check</th><th>Result</th><th>Detail</th><th>Sources</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<h2>Why this score</h2><ul>{deductions}</ul>
{f'<h2>Ask the clinic</h2><ul>{questions}</ul>' if questions else ''}
<footer>ClinicGuard summarises public sources; it is not medical advice. Missing evidence is not proof of
wrongdoing. ClinicGuard takes no commission from clinics.</footer>
</body></html>
"""
