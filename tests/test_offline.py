"""Offline tests: a scripted fake model and fake Tavily exercise the agent loop without API keys."""
import json
from types import SimpleNamespace as NS

from clinicguard import agent, config
from clinicguard.scoring import score


def call(id_, name, args):
    return NS(id=id_, function=NS(name=name, arguments=json.dumps(args)))


def reply(*tool_calls):
    return NS(choices=[NS(message=NS(content="", tool_calls=list(tool_calls)))],
              usage=NS(prompt_tokens=100, completion_tokens=20))


class FakeClient:
    def __init__(self, script):
        self.script = iter(script)
        self.chat = NS(completions=NS(create=lambda **kw: next(self.script)))


class FakeTavily:
    def search(self, query, include_domains=None):
        return [{"url": "https://registry.example/surgeon", "title": "t", "content": "c"}]

    def extract(self, urls):
        return [{"url": u, "content": "page"} for u in urls]


def report(url):
    return {"clinic_name": "X", "procedure": "Rhinoplasty", "summary": "s",
            "findings": [{"check": "surgeon_credentials", "status": "verified", "detail": "d", "source_urls": [url]},
                         {"check": "clinic_license", "status": "verified", "detail": "d",
                          "source_urls": ["https://registry.example/surgeon/"]}]}


def test_grounded_report_is_accepted():
    client = FakeClient([reply(call("1", "web_search", {"query": "q"})),
                         reply(call("2", "submit_report", report("https://registry.example/surgeon")))])
    r = agent.run("X", "Rhinoplasty", client=client, tavily=FakeTavily())
    assert r.error is None and r.report and r.grounded_ratio == 1.0
    assert r.risk["light"] == "green" and r.steps == 2


def test_ungrounded_citation_triggers_repair():
    client = FakeClient([reply(call("1", "web_search", {"query": "q"})),
                         reply(call("2", "submit_report", report("https://made-up.example"))),
                         reply(call("3", "submit_report", report("https://registry.example/surgeon")))])
    r = agent.run("X", "Rhinoplasty", client=client, tavily=FakeTavily())
    assert r.grounded_ratio == 1.0 and any("Grounding check failed" in e for e in r.events)


def test_missing_keys_reported():
    r = agent.run("X", "Rhinoplasty", provider_name="nebius") if not config.provider("nebius").api_key else None
    if r:
        assert "NEBIUS_API_KEY" in r.error


def test_scoring_rules():
    assert score({"findings": [{"check": "malpractice_news", "status": "concern", "severity": "high"}]})["light"] == "red"
    assert score({"findings": []})["light"] == "yellow"  # both core checks missing: 100 - 50
