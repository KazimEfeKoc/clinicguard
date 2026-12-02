# Submission drafts (Haxthetics / ClinicGuard)

Copy-paste drafts for the submission form. `[TBD]` = still open.
Every number here is measured unless marked "estimate"; sources in `bench/RESULTS.md`.

## 1. Live product link (required)

[TBD: hosted Streamlit URL]

## 2. What did you build, and what problem does it solve? (required)

ClinicGuard is an independent safety check for people booking cosmetic surgery abroad. The patient pastes a
clinic or surgeon name; an AI agent investigates it on the live web and returns a green / yellow / red
report in which every finding links to its source.

The problem: patients travel to Turkey and elsewhere for hair transplants and rhinoplasty at a fraction of
home prices, and the platforms that recommend clinics are paid by those clinics. More and more patients ask
chatbots instead, which answer without sources. Nobody checks the basics for the patient: is the clinic
authorised by the health ministry, is the surgeon a qualified plastic surgeon, are there lawsuits, complaint
patterns, or a suspiciously low price.

What it does:
- Checks six things: ministry authorisation, international accreditation (JCI), surgeon credentials,
  malpractice news, review patterns, pricing.
- Ministry authorisation is checked against the official Turkish Ministry of Health register (4,603
  facilities, refreshed in bulk, no LLM needed).
- Every claim must cite a page the agent actually retrieved; code enforces it, unsupported claims are
  downgraded to "not found".
- The colour is computed by deterministic rules, not by the model, and the app explains how the score was
  computed and compares two clinics side by side.
- Evidence is cached per check with expiry (news 7 days, licence 30, accreditation 90), so a repeat check
  costs nothing.

Business: the patient pays, clinics pay nothing and get no ranking. Free: instant Ministry licence check (no
model call). €29: full sourced report for one clinic. €59: compare three clinics. Later: insurers and medical
travel assistance providers (B2B).

## 3. Models and Token Factory use (required)

NVIDIA Nemotron 3 Super (`nvidia/nemotron-3-super-120b-a12b`), served on
Nebius Token Factory through its OpenAI-compatible API, is the investigating agent: it plans which checks
to run, calls web search and page-reading tools (Tavily), decides when evidence is insufficient and digs
deeper, and writes structured findings through a strict function-calling schema. GPT-5.5 is used only as
the baseline in our benchmark. Measured on Token Factory: 12 model steps, 10 searches and 1 page read for
one clinic, 100% of its citations retrieved, function calling worked first time.

## 4. Measurable model advantage (required)

Same agent, same clinic (Acibadem Maslak Hospital, rhinoplasty), cache off:

| Model | Tokens | Latency | Cost / report | Verdict | Grounded citations |
|---|---|---|---|---|---|
| GPT-5.5 (baseline) | 99.8k | 104 s | $0.61 | yellow 65 | 100% |
| **Nemotron 3 Super on Token Factory** | 93.6k | **44 s** | **$0.030** | green 100* | 100% |

All measured. **~20x cheaper and ~2.4x faster at almost the same token count.** Prices: GPT-5.5 $5 / $30 per
1M tokens, Nemotron 3 Super on Token Factory $0.30 / $0.90. At €29 per report, model cost drops from ~2% of
revenue to ~0.1%, which also pays for a free tier.

\* Nemotron's first verdict was too optimistic: with no surgeon named it chose one itself, and it rated reviews
without searching the complaint platform. We turned both into rules enforced in code for every model (no
surgeon named = "ask which surgeon will operate"; reviews need a complaint-platform search), with offline
tests. The re-run on the fixed code is in progress.
Architecture on top of the model: a repeat check of the same clinic costs 0 tokens and returns in 0 s
(evidence cache, measured), and the licence check needs no model call at all when the clinic is in the
ministry register.

## 5. Responsible design (optional)

- No commissions: the patient pays, so recommendations are not for sale.
- Evidence, not verdicts by the model: the model only reports evidence; the colour comes from fixed rules
  and every point deducted is shown with its source.
- Grounding enforced in code: a claim citing a page the agent did not retrieve never reaches the patient.
- Missing evidence is not wrongdoing: "no record found" is neutral wording; never accusations, which also
  limits defamation risk.
- Not medical advice, stated on every report.
- Privacy: the patient enters only a clinic or surgeon name, no health data. Review sites are summarised and
  linked, full texts are not stored.
- Open model: can be run in a region and deployment the company controls.

## 6. Pitch slides (required)

`ClinicGuard_Pitch.pdf` / `.pptx` on Efe's desktop (8 slides). Upload to Google Slides or Drive
for a shareable link.

## 7. NVIDIA Nemotron bounty (optional)

See `NEMOTRON.md` (to be finalised with the measured run).
