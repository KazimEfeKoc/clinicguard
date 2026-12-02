"""Minimal, low-cost Nebius Token Factory smoke test: one chat reply and one tool call. No web search.

Usage: .venv\\Scripts\\python -m bench.smoke_nebius   (about 400 tokens, well under $0.001)
"""
import json
import time

from openai import OpenAI

from clinicguard import config

# fallback USD per 1M tokens when .env has no price (bench/RESULTS.md, not from the official page)
FALLBACK_PRICE = (0.30, 0.90)

TOOL = {"type": "function", "function": {
    "name": "submit_check", "description": "Report one safety check result.",
    "parameters": {"type": "object", "properties": {
        "check": {"type": "string", "enum": ["clinic_license", "reviews"]},
        "status": {"type": "string", "enum": ["verified", "not_found", "concern"]}},
        "required": ["check", "status"]}}}


def main():
    prov = config.provider("nebius")
    if missing := prov.missing():
        raise SystemExit("Missing in .env: " + ", ".join(missing))
    client = OpenAI(base_url=prov.base_url, api_key=prov.api_key)
    p_in, p_out = (prov.price_in, prov.price_out) if prov.price_in or prov.price_out else FALLBACK_PRICE
    total_in = total_out = 0

    t = time.perf_counter()
    r = client.chat.completions.create(model=prov.model, max_tokens=50, messages=[
        {"role": "user", "content": "Reply with exactly: ClinicGuard OK"}])
    chat_s = time.perf_counter() - t
    total_in += r.usage.prompt_tokens
    total_out += r.usage.completion_tokens
    print(f"1. chat       {chat_s:5.1f}s  {r.usage.prompt_tokens:>4} in / {r.usage.completion_tokens:>3} out  "
          f"-> {(r.choices[0].message.content or '').strip()[:80]!r}")

    t = time.perf_counter()
    r = client.chat.completions.create(model=prov.model, max_tokens=200, tools=[TOOL], tool_choice="auto", messages=[
        {"role": "user", "content": "The clinic appears on the Ministry of Health list. Call submit_check once "
                                    "for clinic_license with the right status. Do not write text."}])
    tool_s = time.perf_counter() - t
    total_in += r.usage.prompt_tokens
    total_out += r.usage.completion_tokens
    calls = r.choices[0].message.tool_calls or []
    args = json.loads(calls[0].function.arguments) if calls else None
    ok = bool(calls) and calls[0].function.name == "submit_check" and args == {"check": "clinic_license",
                                                                                "status": "verified"}
    print(f"2. tool call  {tool_s:5.1f}s  {r.usage.prompt_tokens:>4} in / {r.usage.completion_tokens:>3} out  "
          f"-> {calls[0].function.name if calls else 'NO TOOL CALL'} {args}  {'PASS' if ok else 'CHECK'}")

    cost = (total_in * p_in + total_out * p_out) / 1_000_000
    print(f"model {prov.model} | total {total_in} in / {total_out} out | cost ${cost:.6f} "
          f"(at ${p_in}/{p_out} per 1M{'' if prov.price_in else ', fallback price'})")


if __name__ == "__main__":
    main()
