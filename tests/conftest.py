"""Shared test setup: never download the Ministry registry from inside a test run."""
import pytest


@pytest.fixture(autouse=True)
def no_registry_download(monkeypatch):
    monkeypatch.setenv("CLINICGUARD_AUTO_REGISTRY", "0")
