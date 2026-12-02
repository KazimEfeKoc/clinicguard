"""Tool definitions the model can call (OpenAI function-calling format)."""

CHECKS = ["surgeon_credentials", "clinic_license", "accreditation",
          "malpractice_news", "reviews", "pricing", "other"]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the live web. Use include_domains to target registries "
                           "(e.g. a medical society member list or a ministry site).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "include_domains": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_page",
            "description": "Read the full text of up to 3 URLs to verify details found in search results.",
            "parameters": {
                "type": "object",
                "properties": {"urls": {"type": "array", "items": {"type": "string"}, "maxItems": 3}},
                "required": ["urls"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_report",
            "description": "Submit the final evidence report. Every finding with status 'verified' or "
                           "'concern' must cite URLs you actually retrieved with web_search or read_page.",
            "parameters": {
                "type": "object",
                "properties": {
                    "clinic_name": {"type": "string"},
                    "surgeon_name": {"type": "string"},
                    "procedure": {"type": "string"},
                    "summary": {"type": "string", "description": "2-3 neutral sentences for the patient."},
                    "findings": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "check": {"type": "string", "enum": CHECKS},
                                "status": {"type": "string", "enum": ["verified", "not_found", "concern"],
                                           "description": "verified = checked, no problem found; concern = a "
                                                          "problem was found (e.g. complaint patterns); "
                                                          "not_found = no evidence either way."},
                                "severity": {"type": "string", "enum": ["low", "medium", "high"],
                                             "description": "Only for status 'concern'."},
                                "detail": {"type": "string"},
                                "source_urls": {"type": "array", "items": {"type": "string"}},
                            },
                            "required": ["check", "status", "detail", "source_urls"],
                        },
                    },
                    "questions_to_ask": {"type": "array", "items": {"type": "string"},
                                         "description": "Questions the patient should ask the clinic."},
                },
                "required": ["clinic_name", "procedure", "summary", "findings"],
            },
        },
    },
]
