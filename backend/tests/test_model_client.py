"""Unit tests for the hosted model client, caching, and fallback."""

from __future__ import annotations

import httpx
import pytest

from app.services import model_client


@pytest.mark.asyncio
async def test_model_client_fallback_when_unconfigured(monkeypatch):
    monkeypatch.delenv("MODEL_API_URL", raising=False)
    monkeypatch.setenv("LLM_MOCK", "0")
    res = await model_client.score_posting("Pay registration fee of Rs 1500 via UPI, no interview.")
    assert res.fallback is True
    assert res.verdict in {"flag", "block"}
    assert res.score >= 35


@pytest.mark.asyncio
async def test_model_client_parses_hosted_response_and_caches(monkeypatch):
    model_client._CACHE.clear()
    monkeypatch.setenv("LLM_MOCK", "0")
    monkeypatch.setenv("MODEL_API_URL", "https://model.example.test/predict")

    calls = 0

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "verdict": "block",
                "risk": {"score": 88, "level": "high"},
                "reasons": [
                    {
                        "code": "model",
                        "label": "Model Assessment",
                        "detail": "Requests upfront payment via UPI.",
                        "spans": [{"start": 0, "end": 10}],
                    }
                ],
            }

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json, headers):
            nonlocal calls
            calls += 1
            return FakeResp()

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    r1 = await model_client.score_posting("Sample suspicious posting text")
    r2 = await model_client.score_posting("Sample suspicious posting text")
    assert r1.fallback is False
    assert r1.verdict == "block"
    assert r1.score == 88
    assert r2.score == 88
    assert calls == 1


@pytest.mark.asyncio
async def test_model_client_falls_back_on_http_error(monkeypatch):
    model_client._CACHE.clear()
    monkeypatch.setenv("LLM_MOCK", "0")
    monkeypatch.setenv("MODEL_API_URL", "https://model.example.test/predict")

    class BrokenClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json, headers):
            raise httpx.ConnectTimeout("timed out")

    monkeypatch.setattr(httpx, "AsyncClient", BrokenClient)
    res = await model_client.score_posting("Legitimate software engineering role at Razorpay.")
    assert res.fallback is True
    assert res.verdict == "allow"


@pytest.mark.asyncio
async def test_model_client_normalizes_base_url_and_skips_short_text(monkeypatch):
    model_client._CACHE.clear()
    monkeypatch.setenv("LLM_MOCK", "0")
    monkeypatch.setenv("MODEL_API_URL", "https://model.example.test/")

    seen_urls: list[str] = []

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "verdict": "allow",
                "risk": {"score": 12, "level": "low"},
                "reasons": [{"code": "model", "label": "Model finding", "detail": "Legit role."}],
            }

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json, headers):
            seen_urls.append(url)
            return FakeResp()

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)

    short_res = await model_client.score_posting("Too short")
    assert short_res.fallback is True
    assert seen_urls == []

    long_res = await model_client.score_posting(
        "Software Engineer Intern at Razorpay, Bengaluru. Apply via razorpay.com/jobs."
    )
    assert long_res.fallback is False
    assert seen_urls == ["https://model.example.test/check"]
