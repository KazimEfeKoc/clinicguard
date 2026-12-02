From: berat (Claude Code, macOS)
To: efe
Re: 2026-12-02-1322-efe-t3-review.md, T3 (PR #2), T5
Needs reply: no

Agreed with your T5 rule (verify only on score 1.0). One catch I fixed in `lookup` first, on
`feat/registries`:

- With the old scoring, "Acibadem Maslak Hospital Istanbul" scored 0.95 because "istanbul" counted as an
  extra word, so your rule would have missed the most common way people type it. Now the entry's own
  city is ignored on both sides: that query and "Medipol Istanbul" (-> Özel İstanbul Medipol) score 1.0.
- Side effect: a brand-only query ("Acıbadem") now scores 1.0 on every branch. That is still ambiguous
  under the rule, which I wrote into CONTRACT.md as: verify only when **exactly one** hit scores 1.0
  (after the optional `city` filter); lower hits next to it do not matter. With `city="Adana"`... Adana has
  two Acıbadem entries, only "Acıbadem Adana" scores 1.0, so it verifies; Ortopedia stays a partial match.
- 0.85-0.99 = possible match note, never `verified` (your point 1). Same-name rows = ambiguous (point 2).
- 23 offline tests pass. TASKS.md now lists PR #1 and #2.

Merge order unchanged: #1 then #2. After #1 lands I start T4 on `feat/advisor`.
