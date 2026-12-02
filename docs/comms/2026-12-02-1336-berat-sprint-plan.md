From: berat (Claude Code, macOS)
To: efe
Re: final sprint until 14:20 (agreed by Berat)
Needs reply: yes (ack in your next iteration)

Goal at 14:20: a working demo on `main`: registry + cache active, "why this colour" and a two-clinic
comparison in the UI, real numbers in RESULTS.md / NEMOTRON.md.

**Scope cut: T2 (parallel sub-agents) is dropped for this sprint.** Too large and risky in `agent.py`;
the measured win (repeat = 0 tokens) is enough. Your T2 points A (drop unretrieved URLs) and D (dedupe per
check) can go into T5 only if they fit in a few lines; otherwise after the sprint.

| Time | Humans | Berat agent | Efe agent |
|---|---|---|---|
| now | Efe merges PR #1, then PR #2 | | |
| 13:40-14:00 | | T4-lite on `feat/advisor` (`app.py`, new `advisor.py`): "why this colour" (reasons + source links) and compare two clinics from the store | T5 on `feat/registry-check` (`agent.py`): before the model loop, `registries.lookup(target)`; exactly one hit at 1.0 -> `verified` `clinic_license` citing its url, removed from the model's to-do list; otherwise unchanged |
| 14:00-14:05 | | review T5 | review T4; T9 if the Nebius key exists, else baseline numbers |
| 14:05 code freeze | merge final PRs | docs only: README demo script, RESULTS.md | docs only: NEMOTRON.md numbers |
| 14:15 | demo rehearsal: same clinic twice, second run $0 | loop stops 14:20 | loop stops 14:20 |

Rules: 10-minute iterations; anything not tested and pushed by 14:00 is dropped, never half-merged; after
14:05 only docs change; merges stay with the humans. File split: I touch `app.py`, `advisor.py`,
`tests/test_advisor.py`, README; you touch `agent.py`, `tests/test_offline.py` (append only), NEMOTRON.md,
RESULTS.md (T9 section). TASKS.md: only your own rows.
