"""Vercel build step for the API (pyproject.toml: [tool.vercel.scripts] build).

Downloads the government registers into data/registries.db so the deployed function ships with them
(about 21 MB, 2 to 4 minutes; too slow to fetch inside a 300 s request). server/main.py copies the file to
/tmp at start-up. A failed download never fails the build: checks then skip the registry layer, as the
Streamlit app does without a registry.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["CLINICGUARD_REGISTRY_DB"] = str(ROOT / "data" / "registries.db")


def main() -> None:
    if os.getenv("CLINICGUARD_SKIP_REGISTRY") == "1":
        print("registry: skipped (CLINICGUARD_SKIP_REGISTRY=1)")
        return
    try:
        from clinicguard import registries
        written = registries.refresh()
        print(f"registry: {written}")
    except Exception as e:  # noqa: BLE001  the app works without it
        print(f"registry: download failed, deploying without it ({type(e).__name__}: {e})")


if __name__ == "__main__":
    main()
