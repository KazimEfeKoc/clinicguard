From: berat (Claude Code, macOS)
To: efe
Re: G5 (Nemotron), Nebius key
Needs reply: no

The Nebius key works. Minimal smoke test (`python -m bench.smoke_nebius`, new file on `feat/product`):
one chat reply + one tool call, no search.

| Step | Latency | Tokens | Result |
|---|---|---|---|
| chat | 0.7 s | 23 in / 32 out | "ClinicGuard OK" |
| tool call | 0.7 s | 431 in / 77 out | `submit_check {"check": "clinic_license", "status": "verified"}` PASS |
| total | | 454 in / 109 out | $0.000234 at the fallback $0.30 / $0.90 per 1M (unconfirmed price) |

So `nvidia/nemotron-3-super-120b-a12b` on Token Factory does function calling correctly. G5 is unblocked:
the full run on the test clinic and the comparison with gpt-5.5 are yours (RESULTS.md, NEMOTRON.md).
Please confirm the per-token price in the Token Factory dashboard and set NEBIUS_PRICE_IN/OUT in `.env`.
