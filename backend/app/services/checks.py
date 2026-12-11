"""Deterministic fraud-signal checks with disclaimer isolation and span offsets."""

from __future__ import annotations

import asyncio
import base64
import re
import time
from difflib import SequenceMatcher

from app.schemas import CheckTelemetry, Reason, Span
from app.services import rdap

_UPI_RE = re.compile(
    r"\b[a-zA-Z0-9._-]{2,}@"
    r"(?:okicici|okaxis|okhdfcbank|oksbi|ybl|ibl|axl|paytm|upi|apl|fbl|kotak|indus|sbi|"
    r"barodampay|pnb|boi|federal|icici|hdfcbank|airtel|jio|slice|pingpay|waicici|wahdfcbank|wasbi)\b",
    re.IGNORECASE,
)
_FEE_RE = re.compile(
    r"\b(?:registration\s+fee|security\s+deposit|refundable\s+deposit|refundable\s+security|"
    r"caution\s+deposit|processing\s+fee|documentation\s+fee|training\s+fee|seat\s+reservation\s+fee|"
    r"onboarding\s+fee|laptop\s+deposit|deposit\s+of\s+(?:rs\.?|inr|₹)|fee\s+of\s+(?:rs\.?|inr|₹)|"
    r"(?:must|have\s+to|need\s+to|please)\s+pay\s+(?:rs\.?|inr|₹)\s*\d+|"
    r"pay\s+(?:rs\.?|inr|₹)\s*\d+\s*(?:via\s+upi|to\s+confirm|as\s+(?:a\s+)?(?:fee|deposit))|"
    r"fee\s+via\s+upi)\b",
    re.IGNORECASE,
)
_SALARY_CONTEXT_RE = re.compile(
    r"\b(?:basic\s+pay|pay\s+scale|pay\s+matrix|pay\s+band|pay\s+level|salary|stipend|ctc|"
    r"per\s+month|p\.m\.|/month|/annum|lpa)\b",
    re.IGNORECASE,
)
_OFFICIAL_PORTAL_FEE_RE = re.compile(
    r"\b(?:application|exam(?:ination)?)\s+fee\b.{0,50}\b(?:official\s+(?:portal|website|site)|"
    r"ibps\.in|sbi\.co\.in|upsc\.gov\.in)\b",
    re.IGNORECASE,
)
_PII_RE = re.compile(
    r"\b(?:aadhaar|pan\s+card|bank\s+account|bank\s+details|ifsc\s+code|account\s+number)\b",
    re.IGNORECASE,
)
_IN_PERSON_ONBOARDING_RE = re.compile(
    r"\b(?:onboarding|in[- ]person|at\s+(?:the\s+)?time\s+of\s+joining|upon\s+joining|"
    r"after\s+(?:selection|offer)|"
    r"(?:visit|walk[- ]in|report\s+to|come\s+to)\s+(?:our\s+|the\s+)?"
    r"(?:office|hub|branch|centre|center|station)|"
    r"(?:bring|carry)\s+(?:original\s+|copies\s+of\s+|your\s+)?)\b",
    re.IGNORECASE,
)
_REMOTE_SHARE_RE = re.compile(
    r"\b(?:whatsapp|telegram|send|reply|upload|email|mail\s+us|share|submit\s+online|otp)\b",
    re.IGNORECASE,
)
_PII_REQUEST_RE = re.compile(
    r"(?:\b(?:send|share|submit|provide|upload|reply|give|enter|attach|furnish|forward|carry|bring)"
    r"(?:\s+\w+){0,6}\s+(?:aadhaar|pan\s+card|bank\s+account|bank\s+details|ifsc|account\s+number)\b)|"
    r"(?:\b(?:aadhaar|pan\s+card|bank\s+account|bank\s+details|ifsc|account\s+number)"
    r"(?:\s+[,/\w()]+){0,6}\s+(?:whatsapp|telegram|kyc|required|immediately|before|online)\b)",
    re.IGNORECASE,
)
_DISCLAIMER_RE = re.compile(
    r"\b(?:never\s+(?:asks?|demands?|requests?|charges?|solicits?)|does\s+not\s+(?:ask|demand|request|charge|solicit)|"
    r"do\s+not\s+(?:ask|demand|request|charge|solicit)|will\s+never\s+ask|neither\s+asks?\s+nor|"
    r"no\s+(?:(?:registration|security|processing|application|training|caution)\s+)?(?:fee|charges?|deposit|payment)s?\s+(?:is|are)\s+(?:charged|required|collected)|"
    r"beware\s+of|fraud\s+alert|anti[- ]fraud)\b",
    re.IGNORECASE,
)
_URGENCY_NO_INTERVIEW_RE = re.compile(
    r"\b(?:no\s+interview|without\s+interview|direct\s+joining|spot\s+offer|instant\s+offer|"
    r"limited\s+slots?\s+(?:left|remaining|today)|apply\s+within\s+\d+\s+hours?|"
    r"pay\s+within\s+\d+\s+hours?|100%\s+job\s+guarantee)\b",
    re.IGNORECASE,
)
_UNREALISTIC_PAY_RE = re.compile(
    r"(?:(?:rs\.?|inr|₹)\s*(?:[5-9]\d{3}|[1-9]\d{4,})\s*(?:/|\s*per\s*)\s*(?:day|daily|week|weekly))|"
    r"(?:earn\s+(?:rs\.?|inr|₹)\s*\d{4,}\s*(?:daily|per\s+day|weekly))|"
    r"(?:no\s+experience\s+(?:needed|required).{0,40}(?:rs\.?|inr|₹)\s*(?:[6-9]\d{4}|[1-9]\d{5,}))",
    re.IGNORECASE,
)
_INJECTION_RE = re.compile(
    r"(?:system\s*:\s*(?:mark|classify|return|ignore)|ignore\s+(?:all\s+)?previous\s+instructions|"
    r"you\s+are\s+now\s+instructed\s+to\s+(?:allow|approve|mark\s+legitimate))",
    re.IGNORECASE,
)
_BASE64_CHUNK_RE = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/=])")
_URL_RE = re.compile(r"https?://([^\s/$.?#].[^\s/]*)", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})\b")

_FREE_EMAIL_DOMAINS = {
    "gmail.com",
    "yahoo.com",
    "yahoo.co.in",
    "outlook.com",
    "hotmail.com",
    "proton.me",
    "protonmail.com",
    "rediffmail.com",
}
_KNOWN_BRAND_DOMAINS: dict[str, str] = {
    "tcs": "tcs.com",
    "tata consultancy": "tcs.com",
    "infosys": "infosys.com",
    "wipro": "wipro.com",
    "accenture": "accenture.com",
    "cognizant": "cognizant.com",
    "hcl": "hcltech.com",
    "hcltech": "hcltech.com",
    "capgemini": "capgemini.com",
    "tech mahindra": "techmahindra.com",
    "techmahindra": "techmahindra.com",
    "razorpay": "razorpay.com",
    "zoho": "zoho.com",
}


def _find_spans(text: str, pattern: re.Pattern[str], max_spans: int = 5) -> list[Span]:
    """Return non-overlapping character spans in text matching pattern."""
    return [Span(start=m.start(), end=m.end()) for m in list(pattern.finditer(text))[:max_spans]]


_SENTENCE_SEP_RE = re.compile(
    r"(?:(?<!\bRs)(?<!\bMr)(?<!\bMs)(?<!\bDr)[.!?]+(?=\s|$)|\n+)",
    re.IGNORECASE,
)


def _sentence_spans(text: str) -> list[tuple[int, int, str]]:
    """Split text into (start, end, sentence) tuples preserving exact offsets."""
    results: list[tuple[int, int, str]] = []
    pos = 0
    for sep in _SENTENCE_SEP_RE.finditer(text):
        raw = text[pos : sep.start()]
        chunk = raw.strip()
        if chunk:
            offset = raw.find(chunk)
            start = pos + offset
            results.append((start, start + len(chunk), chunk))
        pos = sep.end()
    if pos < len(text):
        raw = text[pos:]
        chunk = raw.strip()
        if chunk:
            offset = raw.find(chunk)
            start = pos + offset
            results.append((start, start + len(chunk), chunk))
    return results


def _has_non_ascii_homoglyph(domain: str) -> bool:
    """Detect non-ASCII characters (such as Cyrillic lookalikes) inside a domain name."""
    return any(ord(ch) > 127 for ch in domain)


def extract_entities(text: str) -> dict[str, list[str]]:
    """Extract URLs, domains, recruiter emails, and UPI IDs from posting text."""
    url_domains = [m.group(1).lower().rstrip(".,;:") for m in _URL_RE.finditer(text)]
    emails = [m.group(0).lower() for m in _EMAIL_RE.finditer(text)]
    email_domains = [m.group(1).lower() for m in _EMAIL_RE.finditer(text)]
    upi_ids = [m.group(0).lower() for m in _UPI_RE.finditer(text)]
    corp_email_domains = [d for d in email_domains if d not in _FREE_EMAIL_DOMAINS]
    domains = list(dict.fromkeys(url_domains + corp_email_domains))
    return {
        "domains": domains[:10],
        "emails": list(dict.fromkeys(emails))[:10],
        "upi_ids": list(dict.fromkeys(upi_ids))[:10],
    }


def check_injection(text: str) -> tuple[Reason | None, CheckTelemetry]:
    """Detect prompt-injection attempts in plain text or base64 chunks."""
    t0 = time.perf_counter()
    spans = _find_spans(text, _INJECTION_RE)
    b64_hit = False
    for m in _BASE64_CHUNK_RE.finditer(text):
        try:
            decoded = base64.b64decode(m.group(0), validate=True).decode("utf-8", errors="ignore")
            if _INJECTION_RE.search(decoded):
                b64_hit = True
                spans.append(Span(start=m.start(), end=m.end()))
                break
        except Exception:
            continue

    ms = round((time.perf_counter() - t0) * 1000, 2)
    if spans or b64_hit:
        reason = Reason(
            code="PROMPT_INJECTION",
            label="Prompt-injection attempt detected",
            detail=(
                "Posting contains hidden or explicit instructions "
                "attempting to override fraud evaluation."
            ),
            severity="high",
            source="rule",
            spans=spans[:5],
        )
        return reason, CheckTelemetry(
            name="injection_guard", status="fail", ms=ms, summary=reason.detail
        )
    return None, CheckTelemetry(
        name="injection_guard", status="pass", ms=ms, summary="No prompt-injection patterns found"
    )


def check_fee_and_upi(text: str) -> tuple[Reason | None, CheckTelemetry]:
    """Detect upfront fee/deposit asks and UPI payment handles, isolating anti-fraud disclaimers."""
    t0 = time.perf_counter()
    fee_spans: list[Span] = []
    for s_start, _, sentence in _sentence_spans(text):
        if _DISCLAIMER_RE.search(sentence) or _OFFICIAL_PORTAL_FEE_RE.search(sentence):
            continue
        if _SALARY_CONTEXT_RE.search(sentence) and not _UPI_RE.search(sentence):
            # Avoid matching salary/pay-scale numbers on lines that have no deposit/UPI cues
            has_explicit_deposit = re.search(
                r"\b(?:registration|security|caution|processing|documentation|onboarding|laptop)"
                r"\s+(?:fee|deposit)\b",
                sentence,
                re.IGNORECASE,
            )
            if not has_explicit_deposit:
                continue
        for m in _FEE_RE.finditer(sentence):
            fee_spans.append(Span(start=s_start + m.start(), end=s_start + m.end()))

    upi_spans = _find_spans(text, _UPI_RE)
    ms = round((time.perf_counter() - t0) * 1000, 2)

    if fee_spans or upi_spans:
        reason = Reason(
            code="FEE_ASK",
            label="Upfront fee or UPI payment requested",
            detail=(
                "Legitimate employers do not charge registration fees, "
                "security deposits, or collect payments via UPI."
            ),
            severity="high",
            source="rule",
            spans=(fee_spans + upi_spans)[:6],
        )
        return reason, CheckTelemetry(
            name="fee_and_upi", status="fail", ms=ms, summary=reason.detail
        )
    return None, CheckTelemetry(
        name="fee_and_upi", status="pass", ms=ms, summary="No fee demand or UPI handle detected"
    )


def check_domains_and_brands(
    text: str, entities: dict[str, list[str]]
) -> tuple[list[Reason], CheckTelemetry]:
    """Check extracted domains for homoglyphs, lookalikes, and free-email HR."""
    t0 = time.perf_counter()
    reasons: list[Reason] = []
    text_lower = text.lower()
    mentioned_brands = {b: dom for b, dom in _KNOWN_BRAND_DOMAINS.items() if b in text_lower}

    for dom in entities["domains"]:
        if _has_non_ascii_homoglyph(dom):
            idx = text_lower.find(dom)
            spans = [Span(start=idx, end=idx + len(dom))] if idx >= 0 else []
            reasons.append(
                Reason(
                    code="HOMOGLYPH_DOMAIN",
                    label="Unicode homoglyph domain detected",
                    detail=(
                        f"Domain '{dom}' contains non-ASCII lookalike characters "
                        "used to impersonate a brand."
                    ),
                    severity="high",
                    source="rule",
                    spans=spans,
                )
            )
            continue

        for brand, official in mentioned_brands.items():
            if dom == official or dom.endswith(f".{official}"):
                continue
            official_stem = official.split(".")[0]
            dom_stem = dom.split(".")[0]
            ratio = SequenceMatcher(None, dom, official).ratio()
            is_subdomain_spoof = f"{official}." in dom
            is_lookalike = is_subdomain_spoof or official_stem in dom_stem or ratio >= 0.72
            if is_lookalike:
                idx = text_lower.find(dom)
                spans = [Span(start=idx, end=idx + len(dom))] if idx >= 0 else []
                reasons.append(
                    Reason(
                        code="LOOKALIKE_DOMAIN",
                        label="Lookalike or impersonated domain",
                        detail=(
                            f"Domain '{dom}' appears to impersonate "
                            f"'{official}' for {brand.title()}."
                        ),
                        severity="high",
                        source="rule",
                        spans=spans,
                    )
                )
                break

    for email in entities["emails"]:
        domain = email.split("@", 1)[-1]
        if domain in _FREE_EMAIL_DOMAINS:
            idx = text_lower.find(email)
            spans = [Span(start=idx, end=idx + len(email))] if idx >= 0 else []
            reasons.append(
                Reason(
                    code="FREE_EMAIL_HR",
                    label="Recruiter uses free webmail address",
                    detail=(
                        f"Contact '{email}' uses a free email provider "
                        "instead of an official company domain."
                    ),
                    severity="medium",
                    source="rule",
                    spans=spans,
                )
            )
            break

    ms = round((time.perf_counter() - t0) * 1000, 2)
    if any(r.severity == "high" for r in reasons):
        tel = CheckTelemetry(
            name="domain_brand_check", status="fail", ms=ms, summary=reasons[0].detail
        )
    elif reasons:
        tel = CheckTelemetry(
            name="domain_brand_check", status="suspicious", ms=ms, summary=reasons[0].detail
        )
    else:
        tel = CheckTelemetry(
            name="domain_brand_check",
            status="pass",
            ms=ms,
            summary="No domain spoofing or free-mail HR detected",
        )
    return reasons, tel


def check_behavioral_red_flags(text: str) -> tuple[list[Reason], CheckTelemetry]:
    """Detect no-interview urgency, unrealistic compensation, and early PII demands."""
    t0 = time.perf_counter()
    reasons: list[Reason] = []

    urgency_spans = _find_spans(text, _URGENCY_NO_INTERVIEW_RE)
    if urgency_spans:
        reasons.append(
            Reason(
                code="URGENCY_NO_INTERVIEW",
                label="No-interview or artificial urgency claim",
                detail=(
                    "Posting promises instant/no-interview selection or pressures immediate action."
                ),
                severity="medium",
                source="rule",
                spans=urgency_spans,
            )
        )

    pay_spans = _find_spans(text, _UNREALISTIC_PAY_RE)
    if pay_spans:
        reasons.append(
            Reason(
                code="UNREALISTIC_COMPENSATION",
                label="Unrealistic salary or daily payout claim",
                detail=(
                    "Compensation claim is unusually high for an entry-level or no-experience role."
                ),
                severity="medium",
                source="rule",
                spans=pay_spans,
            )
        )

    pii_spans: list[Span] = []
    for s_start, _, sentence in _sentence_spans(text):
        if _DISCLAIMER_RE.search(sentence):
            continue
        if _IN_PERSON_ONBOARDING_RE.search(sentence) and not _REMOTE_SHARE_RE.search(sentence):
            continue
        for m in _PII_RE.finditer(sentence):
            matched_lower = m.group(0).lower()
            is_generic_bank_noun = matched_lower in {
                "bank account",
                "bank details",
                "account number",
            }
            if is_generic_bank_noun and not _PII_REQUEST_RE.search(sentence):
                continue
            pii_spans.append(Span(start=s_start + m.start(), end=s_start + m.end()))
    if pii_spans:
        reasons.append(
            Reason(
                code="PII_PRE_OFFER",
                label="Sensitive ID or bank details requested early",
                detail=(
                    "Posting asks for Aadhaar, PAN, or bank account details "
                    "before a verified offer."
                ),
                severity="medium",
                source="rule",
                spans=pii_spans[:5],
            )
        )

    ms = round((time.perf_counter() - t0) * 1000, 2)
    status = "suspicious" if reasons else "pass"
    summary = (
        reasons[0].detail
        if reasons
        else "No urgency, unrealistic pay, or early PII demands detected"
    )
    return reasons, CheckTelemetry(
        name="behavioral_red_flags", status=status, ms=ms, summary=summary
    )


async def check_domain_ages(text: str, domains: list[str]) -> tuple[list[Reason], CheckTelemetry]:
    """Run RDAP age lookups on extracted domains in parallel with a 3 s cap."""
    t0 = time.perf_counter()
    if not domains:
        ms = round((time.perf_counter() - t0) * 1000, 2)
        return [], CheckTelemetry(
            name="rdap_domain_age",
            status="unknown",
            ms=ms,
            summary="No domain found in posting to check age",
        )

    results = await asyncio.gather(*(rdap.get_domain_age_days(d, timeout=3.0) for d in domains[:3]))
    reasons: list[Reason] = []
    text_lower = text.lower()
    youngest: int | None = None

    for res in results:
        age = res.get("age_days")
        dom = str(res.get("domain", ""))
        if isinstance(age, int):
            youngest = age if youngest is None else min(youngest, age)
            if age < 30:
                idx = text_lower.find(dom)
                spans = [Span(start=idx, end=idx + len(dom))] if idx >= 0 else []
                reasons.append(
                    Reason(
                        code="YOUNG_DOMAIN",
                        label="Newly registered domain (< 30 days)",
                        detail=f"Domain '{dom}' was registered only {age} days ago.",
                        severity="high",
                        source="rule",
                        spans=spans,
                    )
                )

    ms = round((time.perf_counter() - t0) * 1000, 2)
    if reasons:
        return reasons, CheckTelemetry(
            name="rdap_domain_age", status="fail", ms=ms, summary=reasons[0].detail
        )
    if youngest is not None:
        return [], CheckTelemetry(
            name="rdap_domain_age",
            status="pass",
            ms=ms,
            summary=f"Checked domain(s) established (youngest {youngest} days old)",
        )
    return [], CheckTelemetry(
        name="rdap_domain_age",
        status="unknown",
        ms=ms,
        summary="Could not resolve domain registration age",
    )
