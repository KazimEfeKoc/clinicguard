# G4: a second country registry

Checked 2026-12-02. Candidate found: **Poland, Rejestr Podmiotów Wykonujących Działalność Leczniczą (RPWDL)**,
the Ministry of Health register of healthcare providers.

| Item | Value |
|---|---|
| Open-data page | https://dane.gov.pl/pl/dataset/728 (API: `https://api.dane.gov.pl/1.4/datasets/728`) |
| Licence | CC BY 4.0 (from the dataset metadata): reuse allowed with attribution |
| Update frequency | daily ("Codziennie") |
| Format | ZIP with CSV (or XML), from the official `rpwdl2.ezdrowie.gov.pl` public API |
| robots.txt | none on `rpwdl2.ezdrowie.gov.pl` (the path returns the web app, no rules) |

Resources we need (active entries only):
- Healthcare providers (clinics, hospitals): `https://rpwdl2.ezdrowie.gov.pl/api/rpwdl-public-resource/ledgers-zip/initial?fileTypeInsideZip=CSV&activityType=HEALTHCARE_PROVIDER&activeLedgers=true`
- Individual physician practices: `...&activityType=PHYSICIAN_PRACTICE&activeLedgers=true`
- Group physician practices: listed as XML/CSV under the same dataset.

Next step: `registries.py` fetcher `pl_rpwdl` (download ZIP, parse CSV columns, store with
`source="pl_rpwdl"`), country gate "Poland" in `agent._registry_scope`, `REGISTRY_COUNTRIES` += Poland in
the UI, offline tests from a small CSV fixture, attribution line ("Source: RPWDL, Ministry of Health of
Poland, CC BY 4.0") on findings.
