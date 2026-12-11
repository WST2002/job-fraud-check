"""Pydantic schemas for job posting analysis requests and responses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    """Input payload for POST /analyze."""

    text: str = Field(
        ..., min_length=30, max_length=20000, description="Raw job or internship posting text"
    )

    @field_validator("text")
    @classmethod
    def _must_have_enough_text(cls, value: str) -> str:
        if len(value.strip()) < 30:
            raise ValueError(
                "Posting text is too short: please paste the entire job or "
                "internship posting description."
            )
        return value


class Span(BaseModel):
    """Character offset range [start, end) in the submitted posting text."""

    start: int = Field(..., ge=0)
    end: int = Field(..., ge=0)


class Reason(BaseModel):
    """Explainable signal from either the trained model, a deterministic check, or policy."""

    code: str
    label: str
    detail: str
    severity: Literal["low", "medium", "high"] = "medium"
    source: Literal["model", "rule", "policy"] = "rule"
    spans: list[Span] = Field(default_factory=list)


class RiskScore(BaseModel):
    """Normalized fraud risk score (0-100) and level."""

    score: int = Field(..., ge=0, le=100)
    level: Literal["low", "medium", "high"]


class CheckTelemetry(BaseModel):
    """Execution status and timing for a single deterministic check."""

    name: str
    status: Literal["pass", "suspicious", "fail", "unknown"]
    ms: float
    summary: str


class AnalyzeTelemetry(BaseModel):
    """Under-the-hood execution trace rendered in Developer Mode."""

    total_ms: float
    model_latency_ms: float
    model_fallback: bool
    model_raw_score: int | None = None
    model_raw_verdict: str | None = None
    policy_override: str | None = None
    checks: list[CheckTelemetry] = Field(default_factory=list)
    entities: dict[str, list[str]] = Field(default_factory=dict)


class AnalyzeData(BaseModel):
    """Unified response payload for POST /analyze."""

    verdict: Literal["allow", "flag", "block"]
    risk: RiskScore
    reasons: list[Reason] = Field(default_factory=list)
    telemetry: AnalyzeTelemetry | None = None
