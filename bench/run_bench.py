"""Run the test set against each provider and print the comparison table.

Usage: .venv\\Scripts\\python -m bench.run_bench [nebius baseline]
"""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from clinicguard import agent

HERE = Path(__file__).parent


def load_cases() -> list[dict]:
    with open(HERE / "testset.csv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["target"].strip() and not r["target"].startswith("TODO")]


def run_case(provider: str, case: dict) -> dict:
    # cache off: each model must research from scratch, or the second one would reuse the first one's evidence
    r = agent.run(case["target"], case["procedure"], provider, use_cache=False)
    light = r.risk["light"] if r.risk else ""
    return {"provider": provider, "id": case["id"], "target": case["target"],
            "expected": case["expected_light"], "got": light,
            "correct": int(light == case["expected_light"]),
            "grounded": "" if r.grounded_ratio is None else round(r.grounded_ratio, 3),
            "cost_usd": round(r.cost_usd, 5), "latency_s": r.latency_s, "steps": r.steps,
            "tokens": r.prompt_tokens + r.completion_tokens, "error": r.error or ""}


def main():
    providers = sys.argv[1:] or ["nebius", "baseline"]
    cases = load_cases()
    if not cases:
        sys.exit("bench/testset.csv has no real cases yet; replace the TODO rows.")

    jobs = [(p, c) for p in providers for c in cases]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda j: run_case(*j), jobs))

    out = HERE / "results.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

    print("| Provider | Accuracy | Grounded | Avg cost / report | Avg latency | Errors |")
    print("|---|---|---|---|---|---|")
    for p in providers:
        rs = [r for r in rows if r["provider"] == p]
        ok = [r for r in rs if not r["error"]]
        g = [r["grounded"] for r in ok if r["grounded"] != ""]
        avg = lambda xs: sum(xs) / len(xs) if xs else 0
        print(f"| {p} | {avg([r['correct'] for r in rs]):.0%} | {avg(g):.0%} | "
              f"${avg([r['cost_usd'] for r in ok]):.4f} | {avg([r['latency_s'] for r in ok]):.1f}s | "
              f"{len(rs) - len(ok)} |")
    print(f"\nDetails: {out}")


if __name__ == "__main__":
    main()
