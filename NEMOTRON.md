# Why Nemotron powers ClinicGuard (NVIDIA side challenge)

> Status 2026-12-02 14:50: one full Nemotron run on Token Factory is measured (below). It is ~20x cheaper and
> ~2.4x faster than gpt-5.5 on the same clinic. Its first verdict exposed two quality gaps, now closed in code
> for every model; a re-run on the fixed code is pending.

## What Nemotron does in the agent
Nemotron is the investigator. For each clinic it decides which of the open checks to run (surgeon
credentials, accreditation, malpractice news, review patterns, pricing; the ministry licence is often
settled before the model starts), calls web search and page-reading tools (Tavily), decides when the
evidence is insufficient and digs deeper, searches in English and the clinic's local language, and writes
structured findings through function calling. The order and depth of the investigation are its decisions;
nothing is hard-coded except the guardrails below.

## Why it matters
Multi-step tool use is the product. A chatbot answer about a surgeon's credentials is a guess; this agent
has to find a page, read it, and cite it, and code checks that it did. The work is long (one baseline run:
14 model steps, 31 searches, 4 page reads), so per-token price decides whether a €29 report is viable:
measured on the same clinic, GPT-5.5 cost $0.61 and took 104 s, Nemotron 3 Super on Token Factory cost
$0.030 and took 44 s at almost the same token count ($0.30 / $0.90 versus $5 / $30 per 1M tokens).

## How we maximise its capabilities
- **Function calling with a strict schema** (`submit_report`): every finding is
  `{check, status, severity, detail, source_urls}`.
- **Grounding enforced in code**: a report citing pages Nemotron never retrieved is sent back for repair
  (up to 2 times); after that, unretrieved URLs are dropped and a claim left without sources becomes
  `not_found`. Nothing unsupported reaches the patient.
- **Less work for the model**: the Turkish Ministry of Health register (4,603 facilities) verifies the licence
  without an LLM call when there is exactly one exact match, and an evidence cache with per-check expiry
  (news 7 days, licence 30, accreditation and surgeon 90) means a repeat check costs 0 tokens.
- **Deterministic scoring** on top of Nemotron's evidence: fixed rules set the colour, and the UI shows every
  point deducted with its source, so verdicts are explainable.

## Evaluation
Same clinic (Acibadem Maslak Hospital, rhinoplasty), cache off. Details in `bench/RESULTS.md`.

| Model | Steps | Tokens (in + out) | Latency | Cost / report | Verdict | Grounded citations |
|---|---|---|---|---|---|---|
| GPT-5.5, run A (before registry) | 14 | 349,494 + 4,764 | 173 s | $1.89 | yellow 65 | 100% |
| GPT-5.5, run 3 (registry + location) | 6 | 95,403 + 4,383 | 104 s | $0.61 | yellow 65 | 100% |
| **Nemotron 3 Super on Token Factory** | 12 | 90,558 + 3,013 | **44 s** | **$0.030** | green 100* | 100% |
| Repeat check, any model (measured) | 0 | 0 | 0 s | $0 | same verdict | 100% (stored) |

\* The green came from two quality gaps, not from Nemotron being right: with no surgeon named it chose one
of the hospital's surgeons and verified them, and it rated reviews from marketing aggregators without
searching the complaint platform. Both are now rules in code for every model (no surgeon named ->
`not_found`, "ask which surgeon will operate"; reviews need a complaint-platform search before
`verified`). This is the grounding approach working as intended: the model's freedom is bounded by checks
we can test offline. Measured by Berat on his machine (Tavily keyless, no location); price $0.30 / $0.90
per 1M tokens, to be confirmed in the dashboard.

**Why it matters for the product:** at $0.03 of model cost per report, model spend is about 0.1% of a €29
report, and a free tier (registry licence check, no model call) is affordable.

A labelled multi-clinic test set (`bench/testset.csv`) is not filled yet, so accuracy across clinics is not
measured.
