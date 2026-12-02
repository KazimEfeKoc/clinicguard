# Why Nemotron powers ClinicGuard (NVIDIA side challenge)

> Status 2026-12-02 14:45: the agent runs on any OpenAI-compatible endpoint and is configured for
> `nvidia/nemotron-3-super-120b-a12b` on Nebius Token Factory. Nemotron and baseline numbers below are measured
> (one clinic, one run each). Raw run data is in `bench/runs/`.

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
GPT-5.5 cost $1.89 for that run. Nemotron 3 Super on Token Factory is priced at $0.30 / $0.90 per 1M tokens
versus $5 / $30. On the same clinic it cost $0.0093 per report, about 200x cheaper (measured, one run).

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
Same clinic (Acibadem Maslak Hospital, rhinoplasty), cache off, `MAX_STEPS` 14. Details in `bench/RESULTS.md`.

| Model | Steps | Tokens (in + out) | Latency | Cost / report | Verdict | Grounded citations |
|---|---|---|---|---|---|---|
| GPT-5.5 (baseline, measured) | 14 | 349,494 + 4,764 | 173 s | $1.89 | yellow 65 | 100% |
| Nemotron 3 Super on Token Factory (measured, after fix) | 6 | 25,977 + 1,666 | 16.9 s | $0.0093 | green 75 | 100% |
| Repeat check, any model (measured) | 0 | 0 | 0 s | $0 | same verdict | 100% (stored) |

Against the baseline, Nemotron was about 200x cheaper, about 10x faster and used about 13x fewer tokens.
Caveats:
- One clinic and one run per model, so this is not a statistical result.
- The verdict differs (green 75 vs yellow 65). Nemotron found fewer complaints, so its reviews check was
  less thorough.
- Nemotron runs used Tavily without a key; the baseline used a key. Search results may differ.
- Nemotron prices come from public listings and are not yet confirmed on the Token Factory dashboard.

The first Nemotron run named a surgeon, "Dr. Okan Acıcıbe", although the input named none, and it took
reviews only from aggregator sites. PR #18 fixed both: code now sets `surgeon_credentials` to `not_found`
when no surgeon is named, and the prompt requires a complaint-platform search. The table shows the run
after the fix.

A labelled multi-clinic test set (`bench/testset.csv`) is not filled yet, so accuracy across clinics is not
measured.
