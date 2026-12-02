"""The investigation agent: the model plans the checks and calls tools; code enforces grounding."""
import json
import time
from dataclasses import dataclass, field
from typing import Callable

from openai import BadRequestError, OpenAI

from . import config
from .scoring import score
from .tavily_client import Tavily
from .tools import TOOLS

SYSTEM_PROMPT = """You are ClinicGuard, an independent pre-booking safety investigator for patients \
considering cosmetic surgery abroad. You take no commission from clinics.

Investigate the clinic and surgeon the patient gives you. Decide yourself which checks to run and in \
what order, and dig deeper when something is unclear. Cover at least:
- surgeon_credentials: specialist qualification, membership of national plastic surgery societies and ISAPS
- clinic_license: authorisation by the national health ministry (for Turkey: health tourism authorisation)
- accreditation: international accreditation such as JCI
- malpractice_news: lawsuits, complaints, deaths or regulator actions in the news
- reviews: complaint patterns and signs of fake reviews
- pricing: whether the price is far below the market for this procedure

Rules:
- Only state what your sources show. If you could not find evidence, use status "not_found"; never \
guess and never treat missing evidence as proof of wrongdoing.
- Use neutral language ("no record was found"), never accusations.
- Every "verified" or "concern" finding must cite URLs you actually retrieved.
- Search in English and in the clinic's local language.
- When you are done, call submit_report exactly once."""

MAX_REPAIRS = 2


@dataclass
class RunResult:
    provider: str
    model: str
    report: dict | None = None
    risk: dict | None = None
    events: list[str] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0
    steps: int = 0
    grounded_ratio: float | None = None
    error: str | None = None


def _norm(url: str) -> str:
    return url.strip().rstrip("/").lower()


def grounding_problems(report: dict, seen_urls: set[str]) -> tuple[list[str], float | None]:
    """Return problems with citations, plus the share of cited URLs that were really retrieved."""
    problems, cited, grounded = [], 0, 0
    for i, f in enumerate(report.get("findings", [])):
        urls = f.get("source_urls") or []
        if f.get("status") in ("verified", "concern") and not urls:
            problems.append(f"finding {i} ({f.get('check')}) has no source_urls")
        for u in urls:
            cited += 1
            if _norm(u) in seen_urls:
                grounded += 1
            else:
                problems.append(f"finding {i} cites {u}, which you never retrieved")
    return problems, (grounded / cited if cited else None)


def run(target: str, procedure: str, provider_name: str = "nebius",
        on_event: Callable[[str], None] | None = None,
        client: OpenAI | None = None, tavily: Tavily | None = None) -> RunResult:
    prov = config.provider(provider_name)
    res = RunResult(provider=prov.name, model=prov.model)

    def emit(msg: str):
        res.events.append(msg)
        if on_event:
            on_event(msg)

    if client is None:
        if missing := prov.missing():
            res.error = "Missing settings in .env: " + ", ".join(missing)
            return res
        client = OpenAI(base_url=prov.base_url, api_key=prov.api_key)
    tavily = tavily or Tavily(config.TAVILY_API_KEY)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Clinic / surgeon: {target}\nProcedure: {procedure}"},
    ]
    seen_urls: set[str] = set()
    repairs = 0
    sampling = {"temperature": 0.2}
    start = time.perf_counter()

    def complete():
        nonlocal sampling
        try:
            return client.chat.completions.create(
                model=prov.model, messages=messages, tools=TOOLS, tool_choice="auto", **sampling)
        except BadRequestError as e:
            if sampling and "temperature" in str(e):  # some reasoning models only accept the default
                sampling = {}
                return complete()
            raise

    try:
        for step in range(config.MAX_STEPS):
            res.steps = step + 1
            resp = complete()
            if resp.usage:
                res.prompt_tokens += resp.usage.prompt_tokens
                res.completion_tokens += resp.usage.completion_tokens
            msg = resp.choices[0].message

            if not msg.tool_calls:
                messages.append({"role": "assistant", "content": msg.content or ""})
                messages.append({"role": "user", "content": "Continue the investigation with tools, "
                                                            "or call submit_report if you are done."})
                continue

            messages.append({
                "role": "assistant", "content": msg.content or "",
                "tool_calls": [{"id": tc.id, "type": "function",
                                "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                               for tc in msg.tool_calls],
            })

            for tc in msg.tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args, output = {}, {"error": "arguments were not valid JSON"}
                    name = "_invalid"

                if name == "web_search":
                    emit(f"Searching: {args.get('query')}")
                    hits = tavily.search(args.get("query", ""), include_domains=args.get("include_domains"))
                    seen_urls.update(_norm(h["url"]) for h in hits)
                    output = hits
                elif name == "read_page":
                    urls = (args.get("urls") or [])[:3]
                    emit(f"Reading: {', '.join(urls)}")
                    pages = tavily.extract(urls)
                    seen_urls.update(_norm(p["url"]) for p in pages)
                    output = pages
                elif name == "submit_report":
                    problems, ratio = grounding_problems(args, seen_urls)
                    if problems and repairs < MAX_REPAIRS:
                        repairs += 1
                        emit(f"Grounding check failed ({len(problems)} issues), asking the model to fix them")
                        output = {"error": "Report rejected. Fix these citation problems and resubmit: "
                                           "remove unsupported claims or mark them not_found.",
                                  "problems": problems}
                    else:
                        res.report, res.grounded_ratio = args, ratio
                        res.risk = score(args)
                        emit("Report accepted")
                        output = {"ok": True}
                elif name != "_invalid":
                    output = {"error": f"unknown tool {name}"}

                messages.append({"role": "tool", "tool_call_id": tc.id,
                                 "content": json.dumps(output, ensure_ascii=False)})
            if res.report:
                break
        else:
            res.error = f"No report after {config.MAX_STEPS} steps"
    except Exception as e:  # surface API/network errors in the UI and the benchmark
        res.error = f"{type(e).__name__}: {e}"

    res.latency_s = round(time.perf_counter() - start, 2)
    res.cost_usd = prov.cost(res.prompt_tokens, res.completion_tokens)
    return res
