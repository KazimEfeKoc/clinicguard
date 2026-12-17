"""Write web/src/generated/content.json for the Next.js frontend (web/).

The lists (countries, procedures, titles, checklist...) live in app.py and the UI translations in
clinicguard/i18n.py. The web frontend reads this generated file instead of keeping its own copies, so both
frontends stay in step. Run after changing either file:

    python tools/export_web_content.py

tests/test_web_content.py fails when the committed file is out of date.
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from clinicguard.advisor import CHECK_LABELS  # noqa: E402
from clinicguard.i18n import LANGS, TABLES  # noqa: E402
from clinicguard.places import CITY_COUNTRY  # noqa: E402

OUT = ROOT / "web" / "src" / "generated" / "content.json"
NAMES = ("LIGHTS", "STATUS", "FLAGS", "REGISTRY_NOTES", "PROCEDURES", "CHECKLIST", "EXAMPLES", "TITLES",
         "TITLE_ALIASES", "STEPS", "GOV_HINTS")


def app_constants() -> dict:
    """Evaluate the module-level constants of app.py without importing it (that would start Streamlit)."""
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    values: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in NAMES:
                # literals, plus TITLE_ALIASES, which is built from TITLES with a comprehension
                values[name] = eval(compile(ast.Expression(node.value), "app.py", "eval"), {}, dict(values))
    missing = set(NAMES) - set(values)
    if missing:
        raise SystemExit(f"app.py no longer defines {sorted(missing)}")
    return values


def build() -> dict:
    c = app_constants()
    return {
        "langs": LANGS,
        "messages": {code: TABLES.get(code, {}) for code in LANGS if code != "en"},
        "lights": {k: {"title": v[0], "text": v[1], "colour": v[2]} for k, v in c["LIGHTS"].items()},
        "status": {k: {"icon": v[0], "label": v[1]} for k, v in c["STATUS"].items()},
        "countries": [{"name": k, "flag": v} for k, v in c["FLAGS"].items()],
        "registryNotes": c["REGISTRY_NOTES"],
        "procedures": c["PROCEDURES"],
        "checklist": c["CHECKLIST"],
        "examples": [{"clinic": e[0], "city": e[1], "country": e[2], "procedure": e[3]} for e in c["EXAMPLES"]],
        "titles": c["TITLES"],
        "titleAliases": c["TITLE_ALIASES"],
        "steps": [{"key": k, "label": label} for k, label in c["STEPS"]],
        "govHints": list(c["GOV_HINTS"]),
        "checkLabels": CHECK_LABELS,
        "cityCountry": CITY_COUNTRY,  # keys normalised like store.entity_key (web/src/lib/content.ts: entityKey)
    }


def render() -> str:
    return json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n"


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
