"""Sample reports for demo mode: real runs saved as JSON, shown without API keys or new research.

A sample file is `{"query": {"name", "location", "procedure"}, "report": {...}, "risk": {...},
"metrics": {"latency_s", "cost_usd", "prompt_tokens", "completion_tokens", "grounded_ratio", "model"},
"recorded": "YYYY-MM-DD"}` taken from a real `agent.run`. Never hand-write findings or URLs here.
"""
import json
from pathlib import Path

from .agent import RunResult

SAMPLES_DIR = Path(__file__).resolve().parent / "sample_reports"


def load_samples(directory: Path | None = None) -> list[dict]:
    directory = directory or SAMPLES_DIR
    out = []
    for p in sorted(directory.glob("*.json")) if directory.exists() else []:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data.get("report"), dict) and isinstance(data.get("risk"), dict):
            data["id"] = p.stem
            out.append(data)
    return out


def as_result(sample: dict) -> RunResult:
    m = sample.get("metrics", {})
    return RunResult(provider="sample", model=m.get("model", "recorded run"), report=sample["report"],
                     risk=sample["risk"], events=[f"Sample recorded {sample.get('recorded', '')}: no new research"],
                     prompt_tokens=m.get("prompt_tokens", 0), completion_tokens=m.get("completion_tokens", 0),
                     cost_usd=m.get("cost_usd", 0.0), latency_s=m.get("latency_s", 0.0),
                     grounded_ratio=m.get("grounded_ratio"))
