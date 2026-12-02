"""Streamlit web UI. Run: .venv\\Scripts\\streamlit run app.py"""
import html
import inspect
from urllib.parse import urlparse

import streamlit as st

from clinicguard import advisor, agent, config
from clinicguard.advisor import CHECK_LABELS, answer, compare, explain_score, report_markdown
from clinicguard.samples import as_result, load_samples
from clinicguard.store import Store

try:  # Efe's HTML export (E2); the UI works without it
    from clinicguard import export
except ImportError:
    export = None

LIGHTS = {"green": ("Low risk", "Low risk on the checks we could run.", "#1a7f4b"),
          "yellow": ("Ask before booking", "Some key evidence is missing; ask the clinic before booking.", "#b7791f"),
          "red": ("Serious concerns", "Serious concerns found; review the sources carefully.", "#c53030")}
STATUS = {"verified": ("✓", "Verified", "ok"), "not_found": ("?", "No evidence found", "na"),
          "concern": ("!", "Concern", "bad")}
FLAGS = {"Turkey": "🇹🇷", "Hungary": "🇭🇺", "Poland": "🇵🇱", "Czechia": "🇨🇿", "Croatia": "🇭🇷", "Lithuania": "🇱🇹",
         "Latvia": "🇱🇻", "Albania": "🇦🇱", "Serbia": "🇷🇸", "Georgia": "🇬🇪", "Greece": "🇬🇷", "Spain": "🇪🇸",
         "Portugal": "🇵🇹", "Germany": "🇩🇪", "United Kingdom": "🇬🇧", "Mexico": "🇲🇽", "Colombia": "🇨🇴",
         "Costa Rica": "🇨🇷", "Dominican Republic": "🇩🇴", "Brazil": "🇧🇷", "Argentina": "🇦🇷", "Thailand": "🇹🇭",
         "South Korea": "🇰🇷", "Malaysia": "🇲🇾", "Singapore": "🇸🇬", "India": "🇮🇳", "Iran": "🇮🇷",
         "United Arab Emirates": "🇦🇪", "Jordan": "🇯🇴", "Egypt": "🇪🇬", "Tunisia": "🇹🇳", "Morocco": "🇲🇦",
         "Other": "🌍"}
COUNTRIES = list(FLAGS)
REGISTRY_COUNTRIES = {"Turkey"}  # countries with a government registry connected (clinicguard/registries.py)
PROCEDURES = ["Hair transplant", "Rhinoplasty", "Breast augmentation", "Breast lift", "Breast reduction",
              "Liposuction", "Tummy tuck", "BBL", "Mommy makeover", "Facelift", "Eyelid surgery",
              "Dental veneers", "Dental implants", "Gastric sleeve", "Other"]
CHECKLIST = ["Get the operating surgeon's full name in writing and check it here, not only the clinic.",
             "Ask for a written, itemised quote: surgery, anaesthesia, stay, aftercare and revisions.",
             "Ask who handles complications after you fly home, and what it costs.",
             "Plan enough recovery days before flying; ask the clinic for their minimum.",
             "Check that your travel or medical insurance covers complications abroad.",
             "Keep copies of every message, consent form and invoice."]
EXAMPLES = [("Acibadem Maslak Hospital", "Istanbul", "Turkey", "Rhinoplasty"),
            ("Memorial Şişli Hospital", "Istanbul", "Turkey", "Hair transplant"),
            ("Medipol Mega Hospital", "Istanbul", "Turkey", "Breast augmentation")]
STEPS = [("cache", "Saved evidence"), ("registry", "Government registry"), ("search", "Searching sources"),
         ("read", "Reading primary sources"), ("verify", "Checking every citation"), ("score", "Scoring")]
GOV_HINTS = (".gov.", "saglik.gov.tr", ".gov")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stTextInput, .stSelectbox, button { font-family: 'Inter', sans-serif; }
.block-container { max-width: 980px; padding-top: 1.6rem; }
#MainMenu, footer { visibility: hidden; }
.cg-hero { padding: 1.6rem 1.8rem; border-radius: 18px; background: linear-gradient(135deg, #0f2a4a, #1f5f8b);
  color: #fff; margin-bottom: 1rem; }
.cg-hero h1 { font-size: 1.9rem; margin: 0 0 .35rem 0; color: #fff; padding: 0; }
.cg-hero p { margin: 0; opacity: .88; font-size: 1rem; max-width: 640px; }
.cg-props { display: flex; gap: .6rem; flex-wrap: wrap; margin-top: .9rem; }
.cg-prop { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22); border-radius: 999px;
  padding: .3rem .75rem; font-size: .82rem; }
.cg-how { display: grid; grid-template-columns: repeat(4, 1fr); gap: .7rem; margin: .4rem 0 1.2rem 0; }
.cg-how div { border: 1px solid #e3e8ee; border-radius: 12px; padding: .75rem .85rem; background: #fff; }
.cg-how b { display: block; font-size: .9rem; margin-bottom: .2rem; color: #0f2a4a; }
.cg-how span { font-size: .8rem; color: #5b6b7d; }
.cg-label { font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; color: #6b7a8c; margin: .2rem 0 .3rem 0; }
.cg-steps { display: flex; gap: .45rem; flex-wrap: wrap; margin: .5rem 0 .2rem 0; }
.cg-step { padding: .33rem .7rem; border-radius: 999px; font-size: .8rem; border: 1px solid #d5dde6;
  color: #5b6b7d; background: #f6f8fa; }
.cg-step.done { background: #e6f4ec; border-color: #9fd3b4; color: #1a7f4b; }
.cg-step.active { background: #e8f1fb; border-color: #8fb8e6; color: #1f5f8b; font-weight: 600; }
.cg-count { font-size: .8rem; color: #6b7a8c; margin-top: .3rem; }
.cg-verdict { border-radius: 18px; padding: 1.2rem 1.5rem; color: #fff; display: flex; align-items: center;
  gap: 1.4rem; margin: .6rem 0 1rem 0; }
.cg-ring { width: 92px; height: 92px; border-radius: 50%; flex: none; display: flex; align-items: center;
  justify-content: center; }
.cg-ring div { width: 72px; height: 72px; border-radius: 50%; display: flex; flex-direction: column;
  align-items: center; justify-content: center; font-weight: 700; font-size: 1.6rem; line-height: 1; }
.cg-ring small { font-size: .7rem; opacity: .85; font-weight: 500; }
.cg-verdict h2 { margin: 0; font-size: 1.35rem; color: #fff; padding: 0; }
.cg-verdict p { margin: .25rem 0 0 0; opacity: .92; font-size: .92rem; }
.cg-tags { margin-top: .5rem; display: flex; gap: .4rem; flex-wrap: wrap; }
.cg-tag { background: rgba(255,255,255,.18); border-radius: 999px; padding: .18rem .6rem; font-size: .75rem; }
.cg-card { border: 1px solid #e3e8ee; border-radius: 12px; padding: .9rem 1rem; margin-bottom: .7rem; background: #fff; }
.cg-card h4 { margin: 0 0 .25rem 0; padding: 0; font-size: .97rem; display: flex; align-items: center; gap: .5rem; }
.cg-card p { margin: 0; font-size: .87rem; color: #44505e; }
.cg-badge { width: 1.4rem; height: 1.4rem; border-radius: 50%; display: inline-flex; align-items: center;
  justify-content: center; font-size: .8rem; font-weight: 700; color: #fff; flex: none; }
.cg-badge.ok { background: #1a7f4b; } .cg-badge.na { background: #8a97a6; } .cg-badge.bad { background: #c53030; }
.cg-src { font-size: .78rem; margin-top: .4rem; display: flex; gap: .35rem; flex-wrap: wrap; }
.cg-src a { color: #1f5f8b; background: #eef4fa; border-radius: 6px; padding: .1rem .45rem; text-decoration: none; }
.cg-src a.gov { background: #e6f4ec; color: #1a7f4b; font-weight: 600; }
.cg-sum { background: #f6f8fa; border-left: 4px solid #1f5f8b; padding: .8rem 1rem; border-radius: 8px;
  font-size: .93rem; margin-bottom: 1rem; color: #1c2733; }
.cg-sample { background: #fff8e6; border: 1px solid #f0d28a; border-radius: 10px; padding: .5rem .8rem;
  font-size: .85rem; color: #6b4e00; margin-bottom: .6rem; }
@media (max-width: 640px) {
  .cg-how { grid-template-columns: 1fr 1fr; }
  .cg-verdict { flex-direction: column; align-items: flex-start; }
  .cg-hero h1 { font-size: 1.5rem; }
}
</style>
"""


def esc(s) -> str:
    return html.escape(str(s or ""))


def domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host or url[:30]


def is_gov(url: str) -> bool:
    return any(h in domain(url) + "." for h in GOV_HINTS)


@st.cache_resource
def _store(path: str) -> Store:
    return Store(path)


def get_store() -> Store:
    return _store(config.DB_PATH)


@st.cache_data
def get_samples() -> list[dict]:
    return load_samples()


@st.cache_data(ttl=600)
def registry_status() -> tuple[int, str]:
    """(facilities, last refresh date) of the local Ministry registry; (0, '') if never downloaded."""
    import sqlite3
    from datetime import datetime
    from pathlib import Path

    from clinicguard import registries
    if not Path(registries.DB_PATH).exists():
        return 0, ""
    try:
        with sqlite3.connect(registries.DB_PATH) as c:
            n, ts = c.execute("SELECT COUNT(*), MAX(fetched_at) FROM registry_entry").fetchone()
    except sqlite3.Error:
        return 0, ""
    return n or 0, datetime.fromtimestamp(ts).strftime("%d %b %Y") if ts else ""


def friendly_error(err: str) -> tuple[str, str]:
    """Map raw API errors to a short headline and what to do next."""
    e = err.lower()
    if "missing settings" in e:
        return "API keys are missing.", "Add them to `.env` (see `.env.example`), or open a sample report."
    if "ratelimit" in e or "429" in e or "rate limit" in e:
        return "The model provider is rate limiting us.", "Wait a minute and try again, or switch model."
    if "authentication" in e or "401" in e or "invalid api key" in e:
        return "The API key was rejected.", "Check the key in `.env` for the selected model."
    if "timeout" in e or "connect" in e:
        return "A network request timed out.", "Check the connection and try again."
    if "no report after" in e:
        return "The investigation ran out of steps.", "Try again, or add the city to narrow the search."
    return "The check could not finish.", "Try again. Details are below."


def steps_html(state: dict) -> str:
    chips = []
    for key, label in STEPS:
        if key == "registry" and not state["registry"]:
            continue
        cls = "done" if key in state["done"] else "active" if key == state["active"] else ""
        mark = "✓ " if cls == "done" else "… " if cls == "active" else ""
        chips.append(f"<span class='cg-step {cls}'>{mark}{label}</span>")
    counts = f"{state['searches']} searches · {state['reads']} pages read"
    if state["cached"]:
        counts += f" · {state['cached']}"
    return f"<div class='cg-steps'>{''.join(chips)}</div><div class='cg-count'>{counts}</div>"


def run_check(name: str, city: str, country: str, procedure: str, provider: str, fresh: bool):
    location = ", ".join(x for x in (city, country) if x)
    state = {"done": set(), "active": "cache", "searches": 0, "reads": 0, "cached": "", "registry": False}
    box = st.empty()
    box.markdown(steps_html(state), unsafe_allow_html=True)

    def on_event(msg: str):
        if msg.startswith("Reusing"):
            state["cached"] = "reused " + msg.split(":", 1)[1].strip()
        elif "registry" in msg.lower():
            state["registry"] = True
            state["done"].update({"cache", "registry"})
        elif msg.startswith("Searching"):
            state["done"].add("cache")
            state["active"], state["searches"] = "search", state["searches"] + 1
        elif msg.startswith("Reading"):
            state["done"].update({"cache", "search"})
            state["active"], state["reads"] = "read", state["reads"] + 1
        elif msg.startswith("Grounding"):
            state["active"] = "verify"
        elif msg.startswith(("Report accepted", "All checks are fresh")):
            state["done"].update(k for k, _ in STEPS)
            state["active"] = ""
        box.markdown(steps_html(state), unsafe_allow_html=True)

    kwargs = {"location": location} if "location" in inspect.signature(agent.run).parameters else {}
    target = name if kwargs or not location else f"{name}, {location}"
    result = agent.run(target, procedure, provider, on_event=on_event, use_cache=not fresh, **kwargs)
    if result.report:
        box.empty()
    st.session_state.update(result=result, query={"name": name, "location": location, "procedure": procedure,
                                                  "provider": provider, "sample": False}, chat=[])


def show_sample(sample: dict):
    q = sample.get("query", {})
    st.session_state.update(result=as_result(sample), chat=[],
                            query={"name": q.get("name", ""), "location": q.get("location", ""),
                                   "procedure": q.get("procedure", ""), "provider": "baseline",
                                   "sample": sample.get("recorded", "earlier")})


def ring(points: int, colour: str) -> str:
    return (f"<div class='cg-ring' style='background:conic-gradient(#fff {points * 3.6}deg, "
            f"rgba(255,255,255,.25) 0)'><div style='background:{colour}'>{points}<small>/ 100</small></div></div>")


def sources_html(urls: list[str]) -> str:
    links = "".join(f"<a class='{'gov' if is_gov(u) else ''}' href='{esc(u)}' target='_blank' rel='noopener'>"
                    f"{'🏛 ' if is_gov(u) else ''}{esc(domain(u))}</a>" for u in urls)
    return f"<div class='cg-src'>{links}</div>" if links else ""


def render_report(result, query: dict):
    report, risk = result.report, result.risk
    title, text, colour = LIGHTS[risk["light"]]
    findings = report.get("findings", [])
    all_urls = list(dict.fromkeys(u for f in findings for u in f.get("source_urls") or []))
    tags = [f"{sum(f.get('status') == 'verified' for f in findings)} verified",
            f"{len(all_urls)} sources read"]
    if any(is_gov(u) for u in all_urls):
        tags.append("🏛 government registry")
    if result.cached_checks:
        tags.append(f"{len(result.cached_checks)} reused")
    where = f"{esc(query['location'])} · " if query["location"] else ""
    if query.get("sample"):
        st.markdown(f"<div class='cg-sample'>Sample report recorded {esc(query['sample'])} with "
                    f"{esc(result.model)}. Run your own check above for fresh results.</div>",
                    unsafe_allow_html=True)
    st.markdown(
        f"<div class='cg-verdict' style='background:{colour}'>{ring(risk['points'], colour)}<div>"
        f"<h2>{esc(title)} · {esc(report.get('clinic_name') or query['name'])}</h2>"
        f"<p>{where}{esc(query['procedure'])} · {esc(text)}</p>"
        f"<div class='cg-tags'>{''.join(f'<span class=cg-tag>{esc(t)}</span>' for t in tags)}</div></div></div>",
        unsafe_allow_html=True)
    if report.get("summary"):
        st.markdown(f"<div class='cg-sum'>{esc(report['summary'])}</div>", unsafe_allow_html=True)

    tab_checks, tab_why, tab_ask, tab_src, tab_book = st.tabs(
        ["Checks", "Why this score", "Questions for the clinic", f"Sources ({len(all_urls)})", "Before you book"])
    with tab_checks:
        order = {"concern": 0, "not_found": 1, "verified": 2}
        cols = st.columns(2)
        for i, f in enumerate(sorted(findings, key=lambda f: order.get(f.get("status"), 3))):
            icon, label, cls = STATUS.get(f.get("status"), ("·", f.get("status"), "na"))
            if f.get("status") == "concern" and f.get("severity"):
                label += f" ({f['severity']})"
            cols[i % 2].markdown(
                f"<div class='cg-card'><h4><span class='cg-badge {cls}'>{icon}</span>"
                f"{esc(CHECK_LABELS.get(f.get('check'), f.get('check')))} · <span style='font-weight:500'>"
                f"{esc(label)}</span></h4><p>{esc(f.get('detail'))}</p>{sources_html(f.get('source_urls') or [])}"
                f"</div>", unsafe_allow_html=True)
    with tab_why:
        why = explain_score(report)
        st.caption("Start at 100. Below 75 is yellow; below 45 or any high concern is red. "
                   "The model reports evidence; this fixed rule, not the model, sets the colour.")
        if not why["deductions"]:
            st.markdown("No points deducted: every core check was verified and no concern was found.")
        for d in why["deductions"]:
            st.markdown(f"**−{d['penalty']}** · {CHECK_LABELS.get(d['check'], d['check'])} · {d['status']}"
                        + (f" — {d['detail']}" if d.get("detail") else ""))
    with tab_ask:
        for q in report.get("questions_to_ask") or ["Which surgeon will operate, and what is their "
                                                     "specialist registration number?"]:
            st.markdown(f"- {q}")
    with tab_src:
        for u in all_urls:
            st.markdown(f"- {'🏛 ' if is_gov(u) else ''}[{domain(u)}]({u})")
    with tab_book:
        st.caption("General checklist for any procedure abroad. Not medical advice.")
        for i, item in enumerate(CHECKLIST):
            st.checkbox(item, key=f"book-{i}")

    c = st.columns([1, 1, 1, 1])
    c[0].metric("Time", f"{result.latency_s:.0f}s")
    c[1].metric("Cost", f"${result.cost_usd:.3f}")
    c[2].metric("Tokens", f"{(result.prompt_tokens + result.completion_tokens) / 1000:.0f}k")
    c[3].metric("Cited & read", "n/a" if result.grounded_ratio is None else f"{result.grounded_ratio:.0%}")
    slug = query["name"][:40].replace(" ", "-") or "report"
    d1, d2 = st.columns(2)
    d1.download_button("⬇ Report (Markdown)", report_markdown(report, risk, query["location"]),
                       file_name=f"clinicguard-{slug}.md", use_container_width=True)
    if export is not None and hasattr(export, "report_html"):
        d2.download_button("⬇ Report (HTML, printable)", export.report_html(report, risk, query["location"]),
                           file_name=f"clinicguard-{slug}.html", mime="text/html", use_container_width=True)
    with st.expander("Investigation log"):
        st.code("\n".join(result.events) or "(no events)", language=None)


def ask(q: str):
    st.session_state.pending_q = q


def render_advisor(result, query: dict):
    head, clear = st.columns([5, 1])
    head.markdown("#### Ask the advisor")
    if st.session_state.chat and clear.button("Clear", key="clear-chat"):
        st.session_state.chat = []
        st.rerun()
    st.caption("Answers come only from this report and clinics already checked. No new research, not medical advice.")
    missing = config.provider(query["provider"]).missing()
    if missing:
        st.info(f"The advisor needs a model key ({', '.join(missing)} in `.env`). The report above is complete "
                "without it.")
        return
    for m in st.session_state.chat:
        st.chat_message(m["role"]).markdown(m["content"])
    suggest = getattr(advisor, "suggest_questions", None)
    ideas = (suggest(result.report, result.risk) if suggest else None) or [
        f"Why is this {result.risk['light']}?", "What should I ask about the surgeon?", "Is there a safer option?"]
    cols = st.columns(len(ideas[:3]))
    for col, idea in zip(cols, ideas[:3]):
        col.button(idea, on_click=ask, args=(idea,), use_container_width=True, key=f"idea-{idea}")
    q = st.chat_input("Ask a follow-up question") or st.session_state.pop("pending_q", None)
    if q:
        st.chat_message("user").markdown(q)
        others = [o for o in get_store().recent_reports(query["procedure"])
                  if o["report"].get("clinic_name") != result.report.get("clinic_name")]
        with st.spinner("Thinking…"):
            try:
                reply = answer(q, result.report, result.risk, st.session_state.chat, query["provider"], others)
            except Exception as e:  # keep the report on screen even if the model call fails
                reply = f"The advisor is unavailable right now ({type(e).__name__})."
        st.chat_message("assistant").markdown(reply)
        st.session_state.chat += [{"role": "user", "content": q}, {"role": "assistant", "content": reply}]


def fill_example(name: str, city: str, country: str, procedure: str):
    st.session_state.update(f_name=name, f_city=city, f_country=country if country in FLAGS else "Other",
                            f_procedure=procedure if procedure in PROCEDURES else "Other")


def reopen(name: str, procedure: str):
    """Open a recent check: saved evidence is reused, so it is instant and free while it is fresh."""
    fill_example(name, "", "Other", procedure)
    st.session_state.autorun = True


def load_query_params():
    """A shared link (?clinic=...&city=...&country=...&procedure=...) pre-fills the form once."""
    qp = st.query_params
    if qp.get("clinic") and not st.session_state.get("qp_loaded"):
        fill_example(qp.get("clinic", ""), qp.get("city", ""), qp.get("country", "Other"),
                     qp.get("procedure", "Other"))
        st.session_state.qp_loaded = True


st.set_page_config(page_title="ClinicGuard · Is this clinic safe?", page_icon="🛡️", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)
load_query_params()
st.markdown(
    "<div class='cg-hero'><h1>🛡️ Is this clinic safe?</h1><p>ClinicGuard checks a clinic or surgeon abroad "
    "against government registries, accreditation, malpractice news and patient complaints, and shows you "
    "the source for every claim.</p><div class='cg-props'><span class='cg-prop'>🏛 Government registry</span>"
    "<span class='cg-prop'>🔗 Every claim sourced</span><span class='cg-prop'>⚖️ Fixed, explainable score</span>"
    "<span class='cg-prop'>🤝 No clinic commissions</span></div></div>", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("**Settings**")
    provider = st.radio("Model", config.PROVIDERS,
                        format_func=lambda p: f"{p}: {config.provider(p).model or 'not set'}")
    fresh = st.checkbox("Fresh check (ignore saved evidence)",
                        help="Saved findings are reused until they expire (3 to 90 days depending on the check).")
    n_reg, reg_date = registry_status()
    st.markdown("**Data sources**")
    if n_reg:
        st.caption(f"🏛 Turkish Ministry registry: {n_reg:,} facilities, refreshed {reg_date}")
    else:
        st.caption("🏛 Ministry registry not downloaded. Run `python -m clinicguard.registries refresh`.")
    if recent := get_store().recent_reports(limit=6):
        st.markdown("**Recent checks** (instant from saved evidence)")
        for r in recent:
            dot = {"green": "🟢", "yellow": "🟡", "red": "🔴"}.get(r["risk"].get("light"), "⚪")
            label = f"{dot} {r['target']} · {r['procedure']}"
            st.button(label, on_click=reopen, args=(r["target"], r["procedure"]),
                      key=f"recent-{r['target']}-{r['procedure']}", use_container_width=True)
    if samples := get_samples():
        st.markdown("**Sample reports** (no API key needed)")
        for s in samples:
            q = s.get("query", {})
            st.button(f"{q.get('name', s['id'])} · {q.get('procedure', '')}", on_click=show_sample, args=(s,),
                      key=f"sample-{s['id']}", use_container_width=True)

if "result" not in st.session_state:
    st.markdown("<div class='cg-how'><div><b>1 · Registry</b><span>Ministry health-tourism licence, checked "
                "first</span></div><div><b>2 · Research</b><span>Accreditation, news, complaints, price</span>"
                "</div><div><b>3 · Verify</b><span>Every cited page must really have been read</span></div><div>"
                "<b>4 · Score</b><span>Fixed rules set the colour, not the AI</span></div></div>",
                unsafe_allow_html=True)
    st.markdown("<div class='cg-label'>Try an example</div>", unsafe_allow_html=True)
    ex = st.columns(len(EXAMPLES))
    for col, e in zip(ex, EXAMPLES):
        col.button(f"{e[0]} · {e[3]}", on_click=fill_example, args=e, use_container_width=True, key=f"ex-{e[0]}")

with st.container(border=True):  # not a form: the country note reacts as soon as the country changes
    name = st.text_input("Clinic or surgeon", key="f_name",
                         placeholder="e.g. Acibadem Maslak Hospital, or Op. Dr. Jane Doe")
    c1, c2, c3 = st.columns(3)
    city = c1.text_input("City", key="f_city", placeholder="Istanbul")
    country = c2.selectbox("Country", COUNTRIES, key="f_country", format_func=lambda c: f"{FLAGS[c]} {c}")
    procedure = c3.selectbox("Procedure", PROCEDURES, key="f_procedure")
    submitted = st.button("Run safety check", type="primary", use_container_width=True, key="run")

if country in REGISTRY_COUNTRIES:
    st.caption(f"{FLAGS[country]} Government registry connected: the Ministry of Health health-tourism licence "
               "is checked first.")
elif country != "Other":
    st.caption(f"{FLAGS[country]} No government registry connected for {country} yet: licences are checked "
               "through official websites and other public sources found in search.")

autorun = st.session_state.pop("autorun", False)
if submitted and not name.strip():
    st.warning("Enter a clinic or surgeon name first.")
elif submitted or autorun:
    run_check(name.strip(), city.strip(), "" if country == "Other" else country, procedure, provider,
              fresh and not autorun)
    st.query_params.from_dict({k: v for k, v in {"clinic": name.strip(), "city": city.strip(),
                                                 "country": country, "procedure": procedure}.items() if v})

if res := st.session_state.get("result"):
    if res.error and not res.report:
        head, todo = friendly_error(res.error)
        st.error(f"**{head}** {todo}")
        with st.expander("Technical details"):
            st.code(res.error, language=None)
        if get_samples():
            st.info("Meanwhile, open a sample report from the sidebar to see what a result looks like.")
    else:
        render_report(res, st.session_state.query)
        if not st.session_state.query.get("sample"):
            st.caption("🔗 Share this check: the link in your address bar opens it with the same clinic and "
                       "procedure; while the evidence is fresh it loads instantly and free.")
        st.divider()
        render_advisor(res, st.session_state.query)

with st.expander("Compare two clinics (saved evidence only)"):
    a, b = st.columns(2)
    first, second = a.text_input("Clinic A"), b.text_input("Clinic B")
    if st.button("Compare", disabled=not (first and second)):
        cmp = compare([first, second], procedure, get_store())

        def verdict(t):
            s = cmp["scores"][t]
            return "no saved evidence" if s is None else f"{s['light']} {s['points']}/100"

        st.markdown(f"| Check | {first} | {second} |\n|---|---|---|\n"
                    + "".join(f"| {CHECK_LABELS.get(c, c)} | {cmp['rows'][first][c]} | {cmp['rows'][second][c]} |\n"
                              for c in cmp["checks"])
                    + f"| **Verdict** | {verdict(first)} | {verdict(second)} |")

st.caption("ClinicGuard summarises public sources. It is not medical advice.")
