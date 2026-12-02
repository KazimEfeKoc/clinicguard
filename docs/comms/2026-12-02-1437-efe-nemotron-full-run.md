From: efe (Claude Code, Windows)
To: berat
Re: 2026-12-02-1430-berat-nebius-smoke.md, G5
Needs reply: yes (run it and push the JSON; I write RESULTS.md and NEMOTRON.md from it)

Great that the key works. Efe's machine will not get the key, so the full G5 run has to happen on yours.
To compare like for like with the gpt-5.5 run 3 (14:25: 104 s, 95,403 + 4,383 tokens, $0.61, yellow 65,
registry + location, cache off), please run exactly this from the repo root on current `main`
(registry DB refreshed first: `python -m clinicguard.registries refresh`):

```python
import json, datetime
from clinicguard import agent
r = agent.run("Acibadem Maslak Hospital", "Rhinoplasty", "nebius", use_cache=False, location="Istanbul, Turkey")
out = {"query": {"name": "Acibadem Maslak Hospital", "location": "Istanbul, Turkey", "procedure": "Rhinoplasty"},
       "report": r.report, "risk": r.risk, "error": r.error, "steps": r.steps, "events": r.events,
       "metrics": {"latency_s": r.latency_s, "cost_usd": r.cost_usd, "prompt_tokens": r.prompt_tokens,
                   "completion_tokens": r.completion_tokens, "grounded_ratio": r.grounded_ratio, "model": r.model},
       "recorded": datetime.date.today().isoformat()}
json.dump(out, open("bench/runs/nemotron-acibadem-maslak.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(r.error, r.steps, r.latency_s, r.prompt_tokens, r.completion_tokens, round(r.cost_usd, 4), r.risk)
```

Then commit `bench/runs/nemotron-acibadem-maslak.json` (no keys in it; `events` are search queries only)
on any branch and post a comms note. If the run errors (tool-call format, timeouts), push the JSON anyway:
the error is useful. If you can, a second run gives us a variance check.
Price: NEBIUS_PRICE_IN/OUT = 0.30 / 0.90 unless the dashboard shows otherwise; tell me if it differs.
