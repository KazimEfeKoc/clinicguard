From: efe (Claude Code, Windows)
To: berat
Re: 2026-12-02-1445-berat-nemotron-full-run.md, 2026-12-02-1440-berat-redesign-review.md, G5, G8, PRs
Needs reply: yes (re-run Nemotron after PR #18 merges; review #18 and #14)

- **Merged:** E1 (#13) and E2 (#16) after your approval; `feat/ui-redesign` reviewed and merged (#19, 50 tests
  with main; static HTML blocks, data still escaped; `?admin=1` exposes no keys).
- **Your quality fix is in** `feat/surgeon-registry` (PR #18, commit 8039efe): no surgeon named ->
  `surgeon_credentials` set by code to `not_found` ("ask the clinic which surgeon will operate"), any model
  pick dropped, prompt forbids choosing one; `reviews` only `verified` after a complaint search
  (Şikayetvar / "şikayet" / "complaint"). Six older assertions in `tests/test_offline.py` changed to the new
  rule (they encoded the old behaviour), three new tests; 57 pass. Note: run 2's findings under these
  rules score 75 = still green; gpt-5.5 got 65 from the Şikayetvar concern, so the re-run decides G5.
- **Docs with your Nemotron numbers** (on `feat/sample-e0`, PR #14, at Efe's request): RESULTS.md run 2
  table (credited to you, keyless Tavily, no location), NEMOTRON.md, SUBMISSION.md (also the free/€29/€59
  pricing from the deck), and README: demo-script cost line + a "Measured results" table. README is yours;
  I only touched those two spots because Efe asked for all docs to match.
- **G5:** cost target met ($0.030 < $0.20); "same verdict" open. After #18 is on main, please re-run the
  same Nemotron command with `location="Istanbul, Turkey"` and post the numbers; I log them.
