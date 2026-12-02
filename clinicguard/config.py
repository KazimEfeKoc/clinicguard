"""Settings loaded from .env. Placeholder values ("your-...") count as missing."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _env(name: str, default: str = "") -> str:
    value = os.getenv(name, default).strip()
    return "" if value.startswith("your-") else value


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    api_key: str
    model: str
    price_in: float  # USD per 1M input tokens
    price_out: float  # USD per 1M output tokens

    def missing(self) -> list[str]:
        prefix = self.name.upper()
        return [f"{prefix}_{k}" for k, v in
                {"BASE_URL": self.base_url, "API_KEY": self.api_key, "MODEL": self.model}.items() if not v]

    def cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        return (prompt_tokens * self.price_in + completion_tokens * self.price_out) / 1_000_000


def provider(name: str) -> Provider:
    p = name.upper()
    return Provider(
        name=name.lower(),
        base_url=_env(f"{p}_BASE_URL"),
        api_key=_env(f"{p}_API_KEY"),
        model=_env(f"{p}_MODEL"),
        price_in=float(_env(f"{p}_PRICE_IN", "0") or 0),
        price_out=float(_env(f"{p}_PRICE_OUT", "0") or 0),
    )


PROVIDERS = ("nebius", "baseline")
TAVILY_API_KEY = _env("TAVILY_API_KEY")
MAX_STEPS = int(_env("MAX_STEPS", "18") or 18)
DB_PATH = _env("CLINICGUARD_DB") or str(Path(__file__).resolve().parents[1] / "data" / "clinicguard.db")
