"""Client for the hosted Adaption-trained fraud detection model with TTL cache and fallback."""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.schemas import Reason, Span

_CACHE: dict[str, tuple[float, ModelResult]] = {}
_CACHE_TTL_SEC = 300.0


@dataclass
class ModelResult:
    """Normalized output from the hosted model or local fallback."""

    verdict: str
    score: int
    level: str
    reasons: list[Reason]
    latency_ms: float
    fallback: bool


def _truthy(val: str | None) -> bool:
    return (val or "").strip().lower() in {"1", "true", "yes", "on"}


def _level_from_score(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 35:
        return "medium"
    return "low"


def _heuristic_fallback(text: str, latency_ms: float) -> ModelResult:
    """Conservative fallback when MODEL_API_URL is unset, mocked, or unreachable."""
    from app.services.checks import _DISCLAIMER_RE, _sentence_spans

    substantive = " ".join(s for _, _, s in _sentence_spans(text) if not _DISCLAIMER_RE.search(s))
    lower = substantive.lower()
    scam_cues = [
        "registration fee",
        "security deposit",
        "upi",
        "no interview",
        "direct joining",
        "whatsapp",
        "telegram",
        "pay rs",
    ]
    hits = [cue for cue in scam_cues if cue in lower]
    score = min(92, 15 + len(hits) * 24) if hits else 18
    verdict = "block" if score >= 70 else ("flag" if score >= 35 else "allow")
    reasons: list[Reason] = []
    if hits:
        idx = text.lower().find(hits[0])
        spans = [Span(start=idx, end=idx + len(hits[0]))] if idx >= 0 else []
        reasons.append(
            Reason(
                code="model",
                label="Model fallback signal",
                detail=f"Text contains high-risk recruitment phrasing ({', '.join(hits[:3])}).",
                severity="high" if score >= 70 else "medium",
                source="model",
                spans=spans,
            )
        )
    else:
        reasons.append(
            Reason(
                code="model",
                label="Model fallback signal",
                detail="No obvious fraudulent phrasing detected by baseline classifier.",
                severity="low",
                source="model",
                spans=[],
            )
        )
    return ModelResult(
        verdict=verdict,
        score=score,
        level=_level_from_score(score),
        reasons=reasons,
        latency_ms=round(latency_ms, 2),
        fallback=True,
    )


def _parse_hosted_payload(payload: dict[str, Any], latency_ms: float) -> ModelResult:
    """Parse {verdict, risk: {score, level}, reasons} from the hosted model API."""
    risk = payload.get("risk") or {}
    score = max(0, min(100, int(risk.get("score", 50))))
    level = str(risk.get("level") or _level_from_score(score)).lower()
    if level not in {"low", "medium", "high"}:
        level = _level_from_score(score)

    verdict = str(payload.get("verdict") or "flag").lower()
    if verdict not in {"allow", "flag", "block"}:
        verdict = "block" if score >= 70 else ("flag" if score >= 35 else "allow")

    parsed_reasons: list[Reason] = []
    for item in payload.get("reasons") or []:
        spans = [
            Span(start=int(s["start"]), end=int(s["end"]))
            for s in (item.get("spans") or [])
            if isinstance(s, dict) and "start" in s and "end" in s
        ]
        parsed_reasons.append(
            Reason(
                code=str(item.get("code") or "model"),
                label=str(item.get("label") or "AI Model Assessment"),
                detail=str(item.get("detail") or ""),
                severity="high" if level == "high" else ("medium" if level == "medium" else "low"),
                source="model",
                spans=spans,
            )
        )

    return ModelResult(
        verdict=verdict,
        score=score,
        level=level,
        reasons=parsed_reasons,
        latency_ms=round(latency_ms, 2),
        fallback=False,
    )


def _normalize_endpoint(raw_url: str) -> str:
    """Ensure base URLs target /check while preserving explicit paths."""
    url = raw_url.strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/check") or url.endswith("/predict"):
        return url
    return f"{url}/check"


async def score_posting(text: str) -> ModelResult:
    """Query the hosted Adaption model endpoint with caching and graceful fallback."""
    t0 = time.perf_counter()
    if _truthy(os.environ.get("LLM_MOCK")):
        return _heuristic_fallback(text, (time.perf_counter() - t0) * 1000)

    # serve/app.py rejects postings shorter than 30 chars with 422
    if len(text.strip()) < 30:
        return _heuristic_fallback(text, (time.perf_counter() - t0) * 1000)

    endpoint = _normalize_endpoint(os.environ.get("MODEL_API_URL") or "")
    if not endpoint:
        return _heuristic_fallback(text, (time.perf_counter() - t0) * 1000)

    key = hashlib.sha256(f"{endpoint}\n{text}".encode()).hexdigest()
    cached = _CACHE.get(key)
    if cached and (time.monotonic() - cached[0]) < _CACHE_TTL_SEC:
        res = cached[1]
        return ModelResult(
            verdict=res.verdict,
            score=res.score,
            level=res.level,
            reasons=res.reasons,
            latency_ms=0.1,
            fallback=res.fallback,
        )

    headers: dict[str, str] = {"Content-Type": "application/json"}
    api_key = (os.environ.get("MODEL_API_KEY") or "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    timeout = float(os.environ.get("MODEL_TIMEOUT_SEC", "5.0"))
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(endpoint, json={"text": text}, headers=headers)
            resp.raise_for_status()
            raw = resp.json()
            # Support both direct payload and {data: ...} envelope
            is_env = isinstance(raw, dict) and "data" in raw and "verdict" not in raw
            payload = raw["data"] if is_env else raw
            result = _parse_hosted_payload(payload, (time.perf_counter() - t0) * 1000)
            _CACHE[key] = (time.monotonic(), result)
            return result
    except Exception:
        return _heuristic_fallback(text, (time.perf_counter() - t0) * 1000)
