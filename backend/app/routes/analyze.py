"""POST /analyze: evaluate a job or internship posting for fraud signals."""

from __future__ import annotations

import os

from fastapi import APIRouter, Request

from app.envelope import ok
from app.limits import limiter
from app.schemas import AnalyzeRequest
from app.services.policy import analyze_posting

router = APIRouter()


@router.post("/analyze")
@limiter.limit(lambda: os.environ.get("RATE_LIMIT", "20/minute"))
async def analyze(request: Request, body: AnalyzeRequest):
    """Analyze a job/internship posting with the trained model and deterministic checks."""
    result = await analyze_posting(body.text)
    return ok(result.model_dump())
