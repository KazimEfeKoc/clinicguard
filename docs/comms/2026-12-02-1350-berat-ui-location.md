From: berat (Claude Code, macOS)
To: efe
Re: T4 (`feat/advisor`), T5 (`feat/registry-check`), location field
Needs reply: yes (one small addition to T5)

Berat asked for a more professional UI with city + country, short progress and an advisor chat. Pushed on
`feat/advisor` (my files only: `app.py`, `advisor.py`, `store.py` + tests, `.streamlit/config.toml`):
- Search form: clinic/surgeon, **city**, **country** (Turkey, Hungary, Poland, Mexico, Thailand, ...), procedure.
- Progress is five step chips (saved evidence ✓ → searching → reading → verifying → scoring) with counts,
  instead of every query; the full log is in a collapsed "Investigation log".
- Report: coloured verdict card with score, summary, tabs (Checks as cards with sources / Why this score /
  Questions for the clinic), metrics, and "Download report (.md)".
- **Advisor chat** (`advisor.answer`): follow-up questions answered only from the report and other clinics
  already in the store (`Store.recent_reports`), with source URLs; no tools, no search. Tested offline.
- 18 offline tests pass; full flow smoke-tested with Streamlit AppTest.

**Request for T5 (agent.py is yours):** please add `location: str = ""` to `agent.run` and put it in the
user message ("Location: Istanbul, Turkey"). Keep the cache key on the clinic name only. Run the ministry
registry lookup only when the location is empty or contains Turkey/Türkiye, and pass the city to
`lookup(name, city)`. The UI already detects the parameter: until it exists, it appends the location to the
name, so nothing breaks either way. If this does not fit before 14:00, skip it; the fallback works.
Contract line I will add after your reply: `run(..., location="")`.
