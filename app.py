"""Streamlit demo UI. Run: .venv\\Scripts\\streamlit run app.py"""
import streamlit as st

from clinicguard import agent, config
from clinicguard.advisor import compare, explain_score
from clinicguard.store import Store

LIGHTS = {"green": ("🟢", "Low risk on the checks we could run"),
          "yellow": ("🟡", "Some key evidence is missing; ask the clinic before booking"),
          "red": ("🔴", "Serious concerns found; review the sources carefully")}
STATUS_ICON = {"verified": "✅", "not_found": "❔", "concern": "⚠️"}

st.set_page_config(page_title="ClinicGuard", page_icon="🛡️", layout="centered")
st.title("🛡️ ClinicGuard")
st.caption("Independent safety check before you book cosmetic surgery abroad. No clinic commissions.")

with st.sidebar:
    provider = st.radio("Model", config.PROVIDERS, format_func=lambda p: f"{p}: {config.provider(p).model or 'not set'}")
    fresh = st.checkbox("Fresh check (ignore saved evidence)",
                        help="Saved findings are reused until they expire (7 to 90 days depending on the check).")

target = st.text_input("Clinic or surgeon (name or website)")
procedure = st.selectbox("Procedure", ["Hair transplant", "Rhinoplasty", "Breast augmentation",
                                       "Liposuction", "Dental veneers", "Other"])

if st.button("Run safety check", type="primary", disabled=not target):
    with st.status("Investigating…", expanded=True) as status:
        result = agent.run(target, procedure, provider, on_event=st.write, use_cache=not fresh)
        status.update(label="Done" if result.report else "Failed", state="complete" if result.report else "error")

    if result.error and not result.report:
        st.error(result.error)
    else:
        report, risk = result.report, result.risk
        icon, text = LIGHTS[risk["light"]]
        st.subheader(f"{icon} {report.get('clinic_name', target)}: {risk['points']}/100")
        st.write(text)
        st.info(report.get("summary", ""))
        if result.cached_checks:
            st.caption("Reused saved evidence for: " + ", ".join(result.cached_checks)
                       + ". Tick 'Fresh check' in the sidebar to research everything again.")

        with st.expander(f"Why {risk['light']}? How the {risk['points']}/100 was computed"):
            why = explain_score(report)
            if not why["deductions"]:
                st.write("No points deducted: every core check was verified and no concern was found.")
            for d in why["deductions"]:
                sev = f", {d['severity']}" if d.get("severity") else ""
                links = " ".join(f"[source {i + 1}]({u})" for i, u in enumerate(d["source_urls"]))
                st.markdown(f"- **−{d['penalty']}** {d['check']} ({d['status']}{sev}) {d['detail']} {links}")
            st.caption(f"Start at 100. Below 75 is yellow, below 45 or any high concern is red. "
                       f"{len(why['verified'])} checks verified.")

        for f in report.get("findings", []):
            sev = f" ({f['severity']})" if f.get("status") == "concern" and f.get("severity") else ""
            with st.expander(f"{STATUS_ICON.get(f['status'], '')} {f['check']}: {f['status']}{sev}"):
                st.write(f.get("detail", ""))
                for u in f.get("source_urls", []):
                    st.markdown(f"- [{u}]({u})")

        if q := report.get("questions_to_ask"):
            st.markdown("**Ask the clinic:**\n" + "\n".join(f"- {x}" for x in q))

        cols = st.columns(4)
        cols[0].metric("Latency", f"{result.latency_s}s")
        cols[1].metric("Cost", f"${result.cost_usd:.4f}")
        cols[2].metric("Tokens", result.prompt_tokens + result.completion_tokens)
        cols[3].metric("Grounded", "n/a" if result.grounded_ratio is None else f"{result.grounded_ratio:.0%}")

        st.caption("This report summarises public sources. It is not medical advice.")

st.divider()
st.subheader("Compare clinics")
st.caption("Uses saved evidence only (no new research). Run a safety check on each clinic first.")
c1, c2 = st.columns(2)
first, second = c1.text_input("Clinic A"), c2.text_input("Clinic B")
if st.button("Compare", disabled=not (first and second)):
    cmp = compare([first, second], procedure, Store(config.DB_PATH))
    header = f"| Check | {first} | {second} |\n|---|---|---|\n"
    body = "".join(f"| {c} | {cmp['rows'][first][c]} | {cmp['rows'][second][c]} |\n" for c in cmp["checks"])
    verdict = lambda t: "no saved evidence" if cmp["scores"][t] is None else \
        f"{LIGHTS[cmp['scores'][t]['light']][0]} {cmp['scores'][t]['points']}/100"
    st.markdown(header + body + f"| **Verdict** | {verdict(first)} | {verdict(second)} |")
