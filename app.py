"""Streamlit demo UI. Run: .venv\\Scripts\\streamlit run app.py"""
import html
import inspect

import streamlit as st

from clinicguard import agent, config
from clinicguard.advisor import CHECK_LABELS, answer, compare, explain_score, report_markdown
from clinicguard.store import Store

LIGHTS = {"green": ("Low risk", "Low risk on the checks we could run.", "#1a7f4b"),
          "yellow": ("Ask before booking", "Some key evidence is missing; ask the clinic before booking.", "#b7791f"),
          "red": ("Serious concerns", "Serious concerns found; review the sources carefully.", "#c53030")}
STATUS = {"verified": ("✓", "Verified", "ok"), "not_found": ("?", "No evidence found", "na"),
          "concern": ("!", "Concern", "bad")}
COUNTRIES = ["Turkey", "Hungary", "Poland", "Czechia", "Spain", "Mexico", "Colombia", "Brazil", "Thailand",
             "South Korea", "Iran", "Tunisia", "United Arab Emirates", "Other"]
PROCEDURES = ["Hair transplant", "Rhinoplasty", "Breast augmentation", "Liposuction", "Dental veneers",
              "Tummy tuck", "BBL", "Other"]
STEPS = [("cache", "Saved evidence"), ("search", "Searching public sources"), ("read", "Reading primary sources"),
         ("verify", "Verifying every citation"), ("score", "Scoring")]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stTextInput, .stSelectbox, button { font-family: 'Inter', sans-serif; }
.block-container { max-width: 960px; padding-top: 2rem; }
#MainMenu, footer { visibility: hidden; }
.cg-hero { padding: 1.4rem 1.6rem; border-radius: 16px; background: linear-gradient(135deg, #0f2a4a, #1f5f8b);
  color: #fff; margin-bottom: 1.2rem; }
.cg-hero h1 { font-size: 1.7rem; margin: 0 0 .3rem 0; color: #fff; }
.cg-hero p { margin: 0; opacity: .85; font-size: .95rem; }
.cg-steps { display: flex; gap: .5rem; flex-wrap: wrap; margin: .4rem 0 .2rem 0; }
.cg-step { padding: .35rem .7rem; border-radius: 999px; font-size: .82rem; border: 1px solid #d5dde6;
  color: #5b6b7d; background: #f6f8fa; }
.cg-step.done { background: #e6f4ec; border-color: #9fd3b4; color: #1a7f4b; }
.cg-step.active { background: #e8f1fb; border-color: #8fb8e6; color: #1f5f8b; font-weight: 600; }
.cg-count { font-size: .8rem; color: #6b7a8c; margin-top: .3rem; }
.cg-verdict { border-radius: 16px; padding: 1.3rem 1.5rem; color: #fff; display: flex; align-items: center;
  gap: 1.4rem; margin: .6rem 0 1rem 0; }
.cg-score { font-size: 2.6rem; font-weight: 700; line-height: 1; }
.cg-score small { font-size: 1rem; opacity: .8; }
.cg-verdict h2 { margin: 0; font-size: 1.3rem; color: #fff; padding: 0; }
.cg-verdict p { margin: .2rem 0 0 0; opacity: .9; font-size: .92rem; }
.cg-card { border: 1px solid #e3e8ee; border-radius: 12px; padding: .9rem 1rem; margin-bottom: .7rem; background: #fff; }
.cg-card h4 { margin: 0 0 .25rem 0; padding: 0; font-size: .98rem; display: flex; align-items: center; gap: .5rem; }
.cg-card p { margin: 0; font-size: .87rem; color: #44505e; }
.cg-badge { width: 1.4rem; height: 1.4rem; border-radius: 50%; display: inline-flex; align-items: center;
  justify-content: center; font-size: .8rem; font-weight: 700; color: #fff; flex: none; }
.cg-badge.ok { background: #1a7f4b; } .cg-badge.na { background: #8a97a6; } .cg-badge.bad { background: #c53030; }
.cg-src { font-size: .8rem; margin-top: .35rem; } .cg-src a { margin-right: .6rem; color: #1f5f8b; }
.cg-sum { background: #f6f8fa; border-left: 4px solid #1f5f8b; padding: .8rem 1rem; border-radius: 8px;
  font-size: .93rem; margin-bottom: 1rem; color: #1c2733; }
</style>
"""


def esc(s) -> str:
    return html.escape(str(s or ""))


def steps_html(state: dict) -> str:
    chips = []
    for key, label in STEPS:
        cls = "done" if key in state["done"] else "active" if key == state["active"] else ""
        mark = "✓ " if cls == "done" else "… " if cls == "active" else ""
        chips.append(f"<span class='cg-step {cls}'>{mark}{label}</span>")
    counts = f"{state['searches']} searches · {state['reads']} pages read"
    if state["cached"]:
        counts += f" · {state['cached']}"
    return f"<div class='cg-steps'>{''.join(chips)}</div><div class='cg-count'>{counts}</div>"


def run_check(name: str, city: str, country: str, procedure: str, provider: str, fresh: bool):
    location = ", ".join(x for x in (city, country) if x)
    state = {"done": set(), "active": "cache", "searches": 0, "reads": 0, "cached": ""}
    box = st.empty()
    box.markdown(steps_html(state), unsafe_allow_html=True)

    def on_event(msg: str):
        if msg.startswith("Reusing"):
            state["cached"] = "reused " + msg.split(":", 1)[1].strip()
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

    # pass the location as its own field once agent.run supports it (T5); until then append it to the name
    kwargs = {"location": location} if "location" in inspect.signature(agent.run).parameters else {}
    target = name if kwargs or not location else f"{name}, {location}"
    result = agent.run(target, procedure, provider, on_event=on_event, use_cache=not fresh, **kwargs)
    st.session_state.update(result=result, query={"name": name, "location": location, "procedure": procedure,
                                                  "provider": provider}, chat=[])


def render_report(result, query: dict):
    report, risk = result.report, result.risk
    title, text, colour = LIGHTS[risk["light"]]
    where = f"{esc(query['location'])} · " if query["location"] else ""
    st.markdown(
        f"<div class='cg-verdict' style='background:{colour}'><div class='cg-score'>{risk['points']}"
        f"<small>/100</small></div><div><h2>{esc(title)} · {esc(report.get('clinic_name') or query['name'])}</h2>"
        f"<p>{where}{esc(query['procedure'])} · {esc(text)}</p></div></div>", unsafe_allow_html=True)
    if report.get("summary"):
        st.markdown(f"<div class='cg-sum'>{esc(report['summary'])}</div>", unsafe_allow_html=True)

    tab_checks, tab_why, tab_ask = st.tabs(["Checks", "Why this score", "Questions for the clinic"])
    with tab_checks:
        cols = st.columns(2)
        for i, f in enumerate(report.get("findings", [])):
            icon, label, cls = STATUS.get(f.get("status"), ("·", f.get("status"), "na"))
            if f.get("status") == "concern" and f.get("severity"):
                label += f" ({f['severity']})"
            links = "".join(f"<a href='{esc(u)}' target='_blank'>source {j + 1}</a>"
                            for j, u in enumerate(f.get("source_urls") or []))
            src = f"<div class='cg-src'>{links}</div>" if links else ""
            cols[i % 2].markdown(
                f"<div class='cg-card'><h4><span class='cg-badge {cls}'>{icon}</span>"
                f"{esc(CHECK_LABELS.get(f.get('check'), f.get('check')))} · <span style='font-weight:500'>"
                f"{esc(label)}</span></h4><p>{esc(f.get('detail'))}</p>{src}</div>", unsafe_allow_html=True)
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

    c = st.columns([1, 1, 1, 1, 2])
    c[0].metric("Time", f"{result.latency_s:.0f}s")
    c[1].metric("Cost", f"${result.cost_usd:.3f}")
    c[2].metric("Tokens", f"{(result.prompt_tokens + result.completion_tokens) / 1000:.0f}k")
    c[3].metric("Cited & read", "n/a" if result.grounded_ratio is None else f"{result.grounded_ratio:.0%}")
    c[4].download_button("Download report (.md)", report_markdown(report, risk, query["location"]),
                         file_name=f"clinicguard-{query['name'][:40].replace(' ', '-')}.md",
                         use_container_width=True)
    if result.cached_checks:
        st.caption("Reused saved evidence for: " + ", ".join(CHECK_LABELS.get(x, x) for x in result.cached_checks))
    with st.expander("Investigation log"):
        st.code("\n".join(result.events) or "(no events)", language=None)


def render_advisor(result, query: dict):
    st.markdown("#### Ask the advisor")
    st.caption("Answers come only from this report and clinics already checked. No new research, not medical advice.")
    for m in st.session_state.chat:
        st.chat_message(m["role"]).markdown(m["content"])
    if q := st.chat_input("Why is this yellow? What should I ask about the surgeon? Is there a safer option?"):
        st.chat_message("user").markdown(q)
        others = [o for o in Store(config.DB_PATH).recent_reports(query["procedure"])
                  if o["report"].get("clinic_name") != result.report.get("clinic_name")]
        with st.spinner("Thinking…"):
            try:
                reply = answer(q, result.report, result.risk, st.session_state.chat, query["provider"], others)
            except Exception as e:  # keep the report on screen even if the model call fails
                reply = f"The advisor is unavailable right now ({type(e).__name__})."
        st.chat_message("assistant").markdown(reply)
        st.session_state.chat += [{"role": "user", "content": q}, {"role": "assistant", "content": reply}]


st.set_page_config(page_title="ClinicGuard", page_icon="🛡️", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown("<div class='cg-hero'><h1>🛡️ ClinicGuard</h1><p>Independent safety check before you book cosmetic "
            "surgery abroad. Every claim is sourced. No clinic commissions.</p></div>", unsafe_allow_html=True)

with st.sidebar:
    provider = st.radio("Model", config.PROVIDERS,
                        format_func=lambda p: f"{p}: {config.provider(p).model or 'not set'}")
    fresh = st.checkbox("Fresh check (ignore saved evidence)",
                        help="Saved findings are reused until they expire (3 to 90 days depending on the check).")

with st.form("search"):
    name = st.text_input("Clinic or surgeon", placeholder="e.g. Acibadem Maslak Hospital, or Dr. Jane Doe")
    c1, c2, c3 = st.columns(3)
    city = c1.text_input("City", placeholder="Istanbul")
    country = c2.selectbox("Country", COUNTRIES)
    procedure = c3.selectbox("Procedure", PROCEDURES)
    submitted = st.form_submit_button("Run safety check", type="primary", use_container_width=True)

if submitted and name.strip():
    run_check(name.strip(), city.strip(), "" if country == "Other" else country, procedure, provider, fresh)

if res := st.session_state.get("result"):
    if res.error and not res.report:
        st.error(res.error)
    else:
        render_report(res, st.session_state.query)
        st.divider()
        render_advisor(res, st.session_state.query)

with st.expander("Compare two clinics (saved evidence only)"):
    a, b = st.columns(2)
    first, second = a.text_input("Clinic A"), b.text_input("Clinic B")
    if st.button("Compare", disabled=not (first and second)):
        cmp = compare([first, second], procedure, Store(config.DB_PATH))

        def verdict(t):
            s = cmp["scores"][t]
            return "no saved evidence" if s is None else f"{s['light']} {s['points']}/100"

        st.markdown(f"| Check | {first} | {second} |\n|---|---|---|\n"
                    + "".join(f"| {CHECK_LABELS.get(c, c)} | {cmp['rows'][first][c]} | {cmp['rows'][second][c]} |\n"
                              for c in cmp["checks"])
                    + f"| **Verdict** | {verdict(first)} | {verdict(second)} |")

st.caption("ClinicGuard summarises public sources. It is not medical advice.")
