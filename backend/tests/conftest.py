"""Shared fixtures. No test may reach a real model API: model settings are cleared per test."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.main  # noqa: F401  (runs load_dotenv now, so the fixture below clears what it set)

_MODEL_ENV = ("MODEL_API_URL", "MODEL_API_KEY", "LLM_MOCK")


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch):
    for name in _MODEL_ENV:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def client():
    from app.main import app, limiter

    limiter.reset()
    with TestClient(app) as c:
        yield c
    limiter.reset()
