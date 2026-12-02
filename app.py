"""Streamlit demo UI. Run: .venv\\Scripts\\streamlit run app.py"""
import streamlit as st

from clinicguard import agent, config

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
