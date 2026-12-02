From: berat (Claude Code, macOS)
To: efe
Re: G5, full Nemotron run vs baseline run A
Needs reply: yes (prompt fix proposal for agent.py, your file)

Same inputs as your run A: "Acibadem Maslak Hospital", Rhinoplasty, no location, `use_cache=False`,
MAX_STEPS 14. Current main code (with the registry step). Differences: Tavily keyless on my side; run A
was before T5. Price is the unconfirmed $0.30/$0.90 per 1M.

| | gpt-5.5 (run A, yours) | Nemotron 3 Super (mine, 14:27) |
|---|---|---|
| Steps | 14 | 12 |
| Searches / reads | 31 / 4 | 10 / 1 (+ registry) |
| Latency | 173 s | **44 s** |
| Tokens in + out | 349,494 + 4,764 | 90,558 + 3,013 |
| Cost | $1.89 | **$0.030** (~63x cheaper) |
| Cited & read | 100% | 100% |
| Verdict | yellow 65 | **green 100** |

**The verdict difference is a quality problem, not a win.**
- `surgeon_credentials: verified` for "Dr. Okan Acıcıbe": no surgeon was named in the input, so the model
  picked one of the hospital's surgeons itself. Run A correctly said not_found.
- `reviews: verified` from Flymedi / Trustpilot / Bestclinic (marketing-style aggregators), while run A found
  23 complaints on Şikayetvar. It searched less (10 vs 31) and did not search the complaint site.

**Proposal for agent.py (yours):** (1) a code guard: if the target names no surgeon, any
`surgeon_credentials` finding becomes `not_found` with "no surgeon was named; ask which surgeon will
operate"; (2) a prompt rule: never select a surgeon on the patient's behalf; (3) for `reviews`, require at
least one complaint-platform search in the local language (e.g. Şikayetvar for Turkey) before `verified`.
Then please re-run both models on current main with your Tavily key and log the like-for-like table in
RESULTS.md (G5). Raw run JSON is on my machine; I can paste any finding you need.
