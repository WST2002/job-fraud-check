# Traceability

Every MUST in AGENTS.md has a row here. Update a row whenever a feature or its tests change.
Source: **PS-explicit** (stated in the problem statement) · **PS-implicit** (needed to satisfy it) · **User need** (from research/interviews).
Status: `todo` · `in progress` · `done` (tested + demoable) · `cut` (moved to WON'T).

| Req ID | Requirement | Source | Feature | Test(s) | Demo moment | Status |
|---|---|---|---|---|---|---|
| R1 | Analyse job/internship descriptions for suspicious patterns, fee/UPI asks, lookalike/homoglyph domains, and misleading claims | PS-explicit | `POST /analyze` + deterministic checks (`checks.py`, `rdap.py`, `policy.py`) | `backend/tests/test_checks.py`, `backend/tests/test_analyze.py` | Evaluate scam & legit postings | done |
| R2 | Assess potential fraud risk (0-100 score + allow/flag/block verdict) using the trained model with graceful fallback | PS-explicit | `model_client.py` + `policy.py` inside `POST /analyze` | `backend/tests/test_model_client.py`, `backend/tests/test_analyze.py` | Risk gauge + policy override badge | done |
| R3 | Load realistic sample postings (Indian UPI scam, subtle fake posting, legitimate offer) | User need | `GET /samples` + "Load sample case" selector | `backend/tests/test_samples.py`, `frontend/src/app/page.test.tsx` | First click of the demo | done |
| R4 | Generate understandable explanations and highlight suspicious phrases in the posting | PS-explicit | Reason cards + character `spans` highlighter | `backend/tests/test_checks.py`, `frontend/src/app/page.test.tsx` | Click reason to highlight span | done |
| R5 | Provide an accessible interface with EZ Mode (clean student view) and Advanced Mode (under-the-hood telemetry) toggle | PS-explicit | Top-right mode switch (`ModeToggle`) + dual-mode workspace | `frontend/src/app/page.test.tsx`, `frontend/e2e/demo-path.spec.ts` | Toggle EZ -> Advanced mode | done |

## Non-functional requirements
| Req ID | Requirement | Evidence | Status |
|---|---|---|---|
| NF2 | Accessible (WCAG 2.2 AA target, axe clean) | `frontend/e2e/demo-path.spec.ts` | done |
| NF3 | Secure by default (headers, CORS, rate limit, validation, injection guard) | SECURITY.md, `backend/tests/test_analyze.py` | done |
| NF4 | CI green (lint, types, tests, coverage >= 75%, audits) | `.github/workflows/ci.yml` | done |
