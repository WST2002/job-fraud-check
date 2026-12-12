# Dataset and model

## The problem

Students and freshers get job and internship postings on portals, college groups, Telegram and WhatsApp. Some of them are scams: a "registration fee" before joining, a famous company name with a personal Gmail address, direct joining without an interview. A student who trusts one loses money, documents or weeks of a placement season.

The base model does not help here without training. Asked to check the postings in our held-out set, the untrained Qwen3.5-2B caught 1 fraudulent posting out of 108.

## What we built

A small model (Qwen3.5-2B, Apache-2.0) trained with Adaption to read one posting and answer in a fixed format:

```
Verdict: Fraudulent or Legitimate
Risk: High, Medium or Low
Reasons:
- 2 to 4 short reasons, each pointing to something in the posting
```

The API turns this into `allow`, `flag` or `block` with a risk score from 0 to 100 and the reasons.

## Results on postings the model never saw

300 postings were held out. The 58 whose description text also appears in a training posting are not scored, which leaves 242 (108 fraudulent, 134 legitimate).

| | Base model, untrained | Our trained model |
|---|---|---|
| Fraudulent postings caught | 1 of 108 (0.9%) | **100 of 108 (92.6%)** |
| Accuracy | 55.4% | **87.6%** |
| Answers in the exact format | 93 of 242 | **242 of 242** |
| Hand-written India cases (8 scams, 8 genuine incl. TCS, Amazon, a bank) | | **16 of 16** |
| Postings written the way students get them: WhatsApp forwards, Telegram task offers, Hinglish, typos, government jobs with an exam fee (13 scams, 12 genuine) | | **25 of 25** |
| The whole app (model + rule checks + policy) on those 41 hand-written postings | | **41 of 41** |

How the 242 postings fall into the three API verdicts (risk score 50+ = flag, 80+ = block):

| | allow | flag (review) | block |
|---|---|---|---|
| Fraudulent (108) | 8 | 25 | 75 |
| Legitimate (134) | 112 | 14 | 8 |

The accuracy, fraud-caught, false-alarm and format numbers on the 242 held-out postings are reproduced by `pip install pandas` and `python scripts/score.py kaggle/out-prob-test-r6/answers.csv`; the answers of each scored run are in `kaggle/out-*/answers.csv`, and the answers on the hand-written postings in `kaggle/out-real-user-r6` and `kaggle/out-e2e-final-v4`.

## How the dataset was made with Adaption

| Step | Adaption feature | Result |
|---|---|---|
| Public postings with a checked label only (EMSCAD, CC0) turned into full answers with reasons grounded in each posting | Adaptive Data | 446 fraudulent + 3,516 legitimate rows kept after format and label checks |
| India-style postings as students see them (fee by UPI, task schemes, paid certificates, genuine startups, banks, NGOs) | Invent a Dataset | 274 fraudulent + 326 legitimate rows |
| Both verdicts balanced: 4,562 different postings, the real fraudulent ones repeated until both verdicts are equal | | 7,684 training rows, 3,842 per verdict |

Rows are kept only when the answer has the exact format, the verdict equals the checked label and the risk fits the verdict. Duplicate postings are removed before the split.

## How the model was trained

Adaption AutoScientist, six runs (five on Qwen3.5-2B, one on Qwen3.5-4B). The runs below were scored on the same held-out postings to compare them:

| Run | Change | Fraud caught | Legitimate marked fraudulent | Accuracy |
|---|---|---|---|---|
| Base model | none | 1 of 108 | 1 of 134 | 55.4% |
| 2 | first training file | 42 of 108 | 11 of 134 | 68.2% |
| 4 | more epochs, higher learning rate | 78 of 108 | 19 of 134 | 79.8% |
| 5 | both verdicts balanced | 99 of 108 | 36 of 134 | 81.4% |
| **6 (final)** | 2,419 more genuine postings | **100 of 108** | **22 of 134** | **87.6%** |

Final run: AutoScientist id `2ba6e862-deb8-4e0c-9e1b-a96db45b354b`, LoRA on Qwen/Qwen3.5-2B, Adaption win rate 0.844.

## On the Adaption dashboard

| What | Screenshot |
|---|---|
| All datasets and AutoScientist runs of this project | [01-datasets-and-runs.png](docs/adaption/01-datasets-and-runs.png) |
| Adaptive Data: public postings turned into full answers | [02-adaptive-data.png](docs/adaption/02-adaptive-data.png) |
| Invent a Dataset: India-style postings | [03-invent-a-dataset.png](docs/adaption/03-invent-a-dataset.png) |
| Final training file, 7,684 rows | [04-final-training-dataset.png](docs/adaption/04-final-training-dataset.png) |
| Final AutoScientist run: win rate 84 against 16 for the base model | [05-autoscientist-win-rate.png](docs/adaption/05-autoscientist-win-rate.png) |

## Model API

`serve/` holds the API (`POST /check`, body `{"text": "<posting>"}`):

```json
{
  "verdict": "block",
  "risk": { "score": 100, "level": "high" },
  "reasons": [
    { "code": "model", "label": "Model finding", "detail": "The posting demands an upfront payment of ₹1,500 ...", "spans": [{ "start": 11, "end": 25 }] }
  ]
}
```

Text that is not a job or internship posting gets a `flag` with the reason `not_a_posting` instead of a model verdict. One check takes about 5 seconds on a GPU (Tesla T4) and about 50 seconds on a 2-core CPU.

Run it: put the trained adapter in `serve/adapter/`, then `pip install -r serve/requirements.txt` and `uvicorn app:app --port 7860` inside `serve/`. Postings pasted as plain text work the same as postings with labelled fields (16 of 16 both ways).

## Repeat it

```
python scripts/build_seed.py            # public data -> seed + held-out files
python scripts/adapt.py run full        # Adaptive Data
python scripts/invent.py run 600        # Invent a Dataset
python scripts/build_final.py           # checks + training files
python scripts/train.py train <run> Qwen/Qwen3.5-2B data=train_balanced
python scripts/score.py kaggle/out-prob-test-r6/answers.csv
```
