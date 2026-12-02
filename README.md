# ClinicGuard

Independent pre-booking safety check for cosmetic surgery abroad. Paste a clinic or surgeon; a Nemotron
agent (served by Nebius Token Factory) investigates with Tavily and returns a sourced green/yellow/red report.

## Setup
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env   # then replace the placeholders
```

## Run
- UI: `.venv\Scripts\streamlit run app.py`
- Offline tests: `.venv\Scripts\python -m pytest -q`
- Benchmark (fill `bench/testset.csv` first): `.venv\Scripts\python -m bench.run_bench nebius baseline`

## Refreshing registries
Official lists are downloaded in bulk and looked up locally, without an LLM call (`clinicguard/registries.py`):
```
.venv\Scripts\python -m clinicguard.registries refresh          # weekly; about 4,600 facilities
.venv\Scripts\python -m clinicguard.registries lookup "Acibadem Maslak Hospital"
```
- Source: Ministry of Health health tourism authorisation lists (hospitals, medical centres, private practices,
  other facilities), four PDFs on shgmturizmdb.saglik.gov.tr. Private practices carry the doctor's name.
- JCI is not downloaded: its site returns HTTP 403 to automated requests, so accreditation stays a web-search check.
- A list that fails to download or parses too short keeps its previous rows.

## How it works
- `clinicguard/agent.py`: tool-calling loop; the model chooses the checks, code enforces that every cited URL was really retrieved
- `clinicguard/scoring.py`: deterministic risk score from the evidence
- `clinicguard/tavily_client.py`: Tavily search/extract (keyless fallback without a key)
- `bench/run_bench.py`: accuracy, grounding, cost and latency per model

Not medical advice. Reports state what public sources show and what could not be found.
