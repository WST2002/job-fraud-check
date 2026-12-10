"""Policy engine combining hosted model output with deterministic verification checks."""

from __future__ import annotations

import time

from app.schemas import AnalyzeData, AnalyzeTelemetry, Reason, RiskScore
from app.services import checks, model_client


def _level_from_score(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 35:
        return "medium"
    return "low"


async def analyze_posting(text: str) -> AnalyzeData:
    """Run input guard, hosted model scoring, and deterministic verification checks."""
    t0 = time.perf_counter()
    entities = checks.extract_entities(text)

    # 1. Input guard (prompt injection)
    inj_reason, inj_tel = checks.check_injection(text)
    if inj_reason is not None:
        total_ms = round((time.perf_counter() - t0) * 1000, 2)
        return AnalyzeData(
            verdict="block",
            risk=RiskScore(score=98, level="high"),
            reasons=[inj_reason],
            telemetry=AnalyzeTelemetry(
                total_ms=total_ms,
                model_latency_ms=0.0,
                model_fallback=False,
                policy_override="policy_injection_blocked",
                checks=[inj_tel],
                entities=entities,
            ),
        )

    # 2. Deterministic checks (sync + async RDAP) and hosted model call
    fee_reason, fee_tel = checks.check_fee_and_upi(text)
    domain_reasons, domain_tel = checks.check_domains_and_brands(text, entities)
    behav_reasons, behav_tel = checks.check_behavioral_red_flags(text)

    age_reasons, age_tel = await checks.check_domain_ages(text, entities["domains"])
    model_res = await model_client.score_posting(text)

    rule_reasons: list[Reason] = []
    if fee_reason:
        rule_reasons.append(fee_reason)
    rule_reasons.extend(domain_reasons)
    rule_reasons.extend(age_reasons)
    rule_reasons.extend(behav_reasons)

    # 3. Policy reconciliation: deterministic high-severity signals override lenient model scores
    final_score = model_res.score
    final_verdict = model_res.verdict
    policy_override: str | None = None

    high_rules = [r for r in rule_reasons if r.severity == "high"]
    med_rules = [r for r in rule_reasons if r.severity == "medium"]

    untrusted = {"LOOKALIKE_DOMAIN", "HOMOGLYPH_DOMAIN", "YOUNG_DOMAIN"}
    if fee_reason and any(r.code in untrusted for r in rule_reasons):
        final_score = max(final_score, 95)
        final_verdict = "block"
        policy_override = "policy_fee_and_untrusted_domain"
    elif high_rules:
        final_score = max(final_score, 85)
        final_verdict = "block"
        policy_override = "policy_high_risk_rule_triggered"
    elif len(med_rules) >= 2:
        final_score = max(final_score, 65)
        if final_verdict == "allow":
            final_verdict = "flag"
        policy_override = "policy_multiple_suspicious_signals"
    elif med_rules and final_verdict == "allow":
        final_score = max(final_score, 45)
        final_verdict = "flag"
        policy_override = "policy_suspicious_signal_upgrade"

    final_level = _level_from_score(final_score)
    all_reasons = rule_reasons + model_res.reasons
    total_ms = round((time.perf_counter() - t0) * 1000, 2)

    return AnalyzeData(
        verdict=final_verdict,  # type: ignore[arg-type]
        risk=RiskScore(score=final_score, level=final_level),  # type: ignore[arg-type]
        reasons=all_reasons,
        telemetry=AnalyzeTelemetry(
            total_ms=total_ms,
            model_latency_ms=model_res.latency_ms,
            model_fallback=model_res.fallback,
            model_raw_score=model_res.score,
            model_raw_verdict=model_res.verdict,
            policy_override=policy_override,
            checks=[inj_tel, fee_tel, domain_tel, age_tel, behav_tel],
            entities=entities,
        ),
    )
