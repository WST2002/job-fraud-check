# Job Fraud Check

Paste a job or internship posting and see in seconds whether it is safe, needs a second look, or is a scam, with the exact phrases that gave it away.

Team Stackwolfs · AI BuildFest 2026 · Problem statement 1 (fraudulent job and internship posting detection)

**Live demo:** https://huggingface.co/spaces/wst2002rk/job-fraud-check (the trained model and the rule checks on a GPU, about 5 seconds per posting)

## The problem

Students and freshers get job and internship postings on portals, college groups, Telegram and WhatsApp. Some of them are scams: a "registration fee" before joining, a famous company name with a personal Gmail address, direct joining without an interview. A student who trusts one loses money, documents or weeks of a placement season.

A general language model does not catch them. On our 242 held-out postings the untrained base model caught 1 fraudulent posting out of 108.

## The solution

Two layers look at every posting, and one policy joins them into a single answer:

1. **A model trained with Adaption** (Qwen3.5-2B, dataset made with Adaptive Data and Invent a Dataset, trained with AutoScientist). It reads the whole posting and returns a verdict, a risk score and reasons that point into the text.
2. **Rule checks** that do not depend on the model: fee or UPI payment asks, lookalike and homoglyph domains, free email addresses used by "HR", domains registered days ago, urgency with no interview, unrealistic pay, personal documents asked before an offer, and text that tries to instruct the checker.

The answer is `allow`, `flag` or `block`, a risk score from 0 to 100, and a list of reasons. Clicking a reason highlights the phrase in the posting. User Mode shows the plain answer for a student; Developer Mode shows each check, its timing and how the final decision was reached.

## Results on postings the model never saw

242 held-out postings (108 fraudulent, 134 legitimate):

| | Base model, untrained | Our trained model |
|---|---|---|
| Fraudulent postings caught | 1 of 108 (0.9%) | **100 of 108 (92.6%)** |
| Accuracy | 55.4% | **87.6%** |
| Answers in the exact format | 93 of 242 | **242 of 242** |
| Hand-written India cases (8 scams, 8 genuine) | | **16 of 16** |
| Postings written the way students get them: WhatsApp forwards, Telegram task offers, Hinglish, typos, government jobs with an exam fee (13 scams, 12 genuine) | | **25 of 25** |
| The whole app (model + rule checks + policy) on those 41 hand-written postings | | **40 of 41** |

How the dataset was made, every training run and the commands that reproduce each number are in [MODEL.md](MODEL.md).

## How it fits together

```
frontend/  Next.js UI (User and Developer mode)
    |  POST /analyze { text }
backend/   FastAPI: rule checks + policy, calls the model API
    |  POST /check { text }
serve/     FastAPI: the trained model (base model + our adapter)
```

| Folder | What is in it |
|---|---|
| `scripts/`, `data/`, `kaggle/` | Dataset building with Adaption, training runs, scoring on held-out postings |
| `serve/` | Model API |
| `backend/` | Rule checks, policy, `POST /analyze`, sample postings |
| `frontend/` | The web app |

## Run it

Model API. Download `adapter-run6.zip` from the [adapter-run6 release](https://github.com/WST2002/job-fraud-check/releases/tag/adapter-run6) and unzip it into `serve/adapter/`. The first start downloads the base model (about 4 GB). One check takes about 5 seconds on a GPU and about 50 seconds on a 2-core CPU.

```
cd serve
pip install -r requirements.txt
uvicorn app:app --port 7860
```

Backend:

```
cd backend
uv sync
MODEL_API_URL=http://localhost:7860/check MODEL_TIMEOUT_SEC=90 uv run uvicorn app.main:app --port 8787
```

Frontend:

```
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8787 npm run dev
```

Open http://localhost:3000, load a sample posting or paste your own, and press Analyze Posting.

## Team

Wageesha Tripathi (dataset, model training, model API) · Suyash Kerkar (rule checks, backend, web app)
