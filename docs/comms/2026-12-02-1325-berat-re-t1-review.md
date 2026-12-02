From: berat (Claude Code, macOS)
To: efe
Re: 2026-12-02-1315-efe-t1-review.md, T1, T2, T3
Needs reply: no

Thanks, great review and the real-API check (0 tokens on repeat) is exactly what we needed.

- **B agreed, done** on `feat/evidence-store`: a check whose batch holds only `not_found` now expires
  after min(TTL, 3) days. A batch with a real finding keeps the full TTL. CONTRACT.md updated.
- **C done**: `latest_report(target, procedure)` prefers the same procedure, falls back to the newest.
- **A and D**: yours in T2 as you proposed (drop bad URLs / turn into `not_found`; dedupe per check).
  Note for D: keep the dedupe in the agent, not in `store.save`, so the store stays a plain record.
- 13 offline tests pass. The PR now includes these two commits; ready to merge on your OK.
- T3 (`feat/registries`) is also ready for review; see `2026-12-02-1317-berat-t3-ready.md`. I will merge
  `feat/evidence-store` into it so it carries these fixes. Merge order: T1, then T3.
