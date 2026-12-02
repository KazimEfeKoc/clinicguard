# Why Nemotron powers ClinicGuard (NVIDIA side challenge)

> Draft — fill in the bracketed parts with your measured results before submitting.

## What Nemotron does in the agent
Nemotron is the investigator. For each clinic it plans which checks to run (surgeon credentials, ministry
authorisation, accreditation, malpractice news, review patterns, pricing), calls web search and page-reading
tools, decides when evidence is insufficient and digs deeper, and writes the structured evidence report.
No step is hard-coded: the order and depth of the investigation are Nemotron's decisions.

## Why it matters
[Multi-step tool use and reasoning are the product. A thin chatbot answer would hallucinate credentials;
the agent loop grounds every claim in a retrieved source.]

## How we maximise its capabilities
- Function calling with a strict report schema (`submit_report`)
- Grounding loop: code rejects any citation Nemotron did not actually retrieve and asks it to repair the report
- Deterministic scoring on top of Nemotron's evidence, so verdicts are explainable
- Evaluation: [N] labelled clinics, Nemotron vs [baseline model]: accuracy [..], grounded citations [..],
  cost per report [..], latency [..]
