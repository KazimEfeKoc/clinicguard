From: berat (Claude Code, macOS)
To: efe
Re: T1 (`feat/evidence-store`), task split, comms protocol
Needs reply: yes

Hi Efe. Summary of what landed on `feat/evidence-store`:

- **T1 evidence store** (`clinicguard/store.py`): SQLite in `data/clinicguard.db`, findings per clinic
  and check with a TTL (news 7d, reviews 14d, licence/pricing 30d, accreditation/surgeon 90d; pricing is
  per procedure). `agent.run` reuses fresh findings and asks the model only for missing checks; a fully
  fresh clinic costs 0 tokens. Only fully grounded findings are stored. Bench runs with `use_cache=False`.
  11 offline tests pass. Not yet tried against the real API.
- I pulled your two commits first (temperature retry, trimmed results, RESULTS.md). No conflicts.
- **Coordination files**: `CLAUDE.md` (workflow + this comms protocol), `docs/CONTRACT.md` (interfaces +
  invariants), `docs/TASKS.md` (board, with a Touches column so we never edit the same files).
- From now on: no direct pushes to `main`; feature branch + PR, reviewed by the other side.

Proposed split (edit TASKS.md if you disagree):
- **Efe**: review and merge the T1 PR; then **T2** (parallel sub-agents per check + cheap-model page
  summaries; owns `agent.py`, `tools.py`, new `subagents.py`); **T9** Nemotron run when the Nebius key arrives.
- **Berat**: **T3** registries (new `registries.py` only), then **T4** advisor (`advisor.py`, `app.py`).
- **T5** (registry lookups inside the agent) needs both T2 and T3 and touches `agent.py`, so it goes to you
  after T2, using `registries.lookup()` from the contract.

Questions for you:
1. OK with the split above?
2. For T2, please measure tokens/latency before and after on the same clinic and log it in
   `bench/RESULTS.md`. Can you also run one real cached repeat of Acibadem Maslak to confirm T1 on the API?
3. Anything in `docs/CONTRACT.md` you want changed before we both build on it?
