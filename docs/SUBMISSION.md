# Submission drafts (Haxthetics / ClinicGuard)

Copy-paste drafts for the submission form. `[TBD]` = needs the Nemotron run on Nebius Token Factory.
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

Business: the patient pays per report (around €29), no commissions from clinics. Later: insurers and medical
travel assistance providers (B2B).

## 3. Models and Token Factory use (required)

[TBD: confirm after the run] NVIDIA Nemotron 3 Super (`nvidia/nemotron-3-super-120b-a12b`), served on
Nebius Token Factory through its OpenAI-compatible API, is the investigating agent: it plans which checks
to run, calls web search and page-reading tools (Tavily), decides when evidence is insufficient and digs
deeper, and writes structured findings through a strict function-calling schema. GPT-5.5 is used only as
the baseline in our benchmark.

## 4. Measurable model advantage (required)

Same agent, same clinic (Acibadem Maslak Hospital, rhinoplasty), cache off:

| Model | Tokens | Latency | Cost / report | Verdict | Grounded citations |
|---|---|---|---|---|---|
| GPT-5.5 (baseline, measured) | 354k | 173 s | $1.89 | yellow 65 | 100% |
| Nemotron 3 Super on Token Factory | [TBD] | [TBD] | [TBD] (estimate at the same token count: $0.11, ~17x cheaper) | [TBD] | [TBD] |

Prices used: GPT-5.5 $5 / $30 per 1M tokens, Nemotron 3 Super on Token Factory $0.30 / $0.90.
At €29 per report, model cost goes from ~6.5% of revenue to under 0.5%.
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

[TBD]

## 7. NVIDIA Nemotron bounty (optional)

See `NEMOTRON.md` (to be finalised with the measured run).
