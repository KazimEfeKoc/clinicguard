# Results log

## Model pricing (USD per 1M tokens)

| Model | Input | Output | Sources (checked 2026-12-02) |
|---|---|---|---|
| gpt-5.5 (baseline, OpenAI) | 5.00 | 30.00 | [Yahoo Finance launch article](https://au.finance.yahoo.com/news/openai-releases-gpt-5-5-184611937.html), [saaspricehub](https://saaspricehub.io/ai-models/openai/gpt-5-5) |
| nvidia/nemotron-3-super-120b-a12b (Nebius Token Factory) | 0.30 | 0.90 | [LiteLLM](https://models.litellm.ai/models/nemotron-3-super-120b-a12b) (cites Token Factory's public model info), [Artificial Analysis](https://artificialanalysis.ai/models/nvidia-nemotron-3-super-120b-a12b/providers) |

Not read from the official pricing pages directly; confirm in the Nebius dashboard. One outlier source listed
gpt-5.5 at $1.50 / $6.00 and was ignored.

## Run 1: gpt-5.5 baseline, 2026-12-02

- Input: `Acibadem Maslak Hospital, Istanbul`, procedure `Rhinoplasty`
- Result: report accepted, **yellow, 65/100**
- 12 model steps, 30 web searches, 4 page reads (EN + TR queries; Ministry of Health DB, JCI, ISAPS, TPRECD, Şikayetvar)
- Latency **140 s**, tokens **434,811 in + 4,885 out**, grounded citations **100%**
- Cost at the prices above: **$2.32** (same token count on Nemotron would be **$0.135**, ~17× cheaper; estimate, not yet measured)

| Check | Status | Note |
|---|---|---|
| surgeon_credentials | not_found | No surgeon named in the input, so no individual surgeon could be verified |
| clinic_license | verified | Health tourism authorisation certificate PDF found on the hospital site |
| accreditation | verified | JCI accreditation stated on official EN/TR pages |
| malpractice_news | not_found | No reliable news of rhinoplasty deaths, regulator action or lawsuits |
| reviews | concern (low) | 23 complaints in the Acibadem plastic surgery category on Şikayetvar |
| pricing | verified | Third-party listing from €3,600, not far below the Turkish market |
| other | verified | 231 rooms, 20 operating rooms, 51 ICU beds |

Takeaways:
- The agent plans its own checks and found a primary source (the authorisation PDF) on its own.
- Token use was too high because tool results are re-sent every step. After this run, search snippets were
  capped at 600 chars and pages at 4,000 chars (commit 86bcf54); the effect is not measured yet.
- The verdict is sensible: missing surgeon name drives the yellow. The UI should encourage entering a surgeon.

## Run 2: Nemotron on Nebius

_Pending: Nebius API key._
