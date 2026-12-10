"""Join the adapted rows and the invented rows into the training file (prompt, completion).

A row is kept only when its answer has the exact format, the verdict equals the checked label (adapted rows)
and the risk fits the verdict. Dropped rows are counted and written to data/final/dropped.csv.
Also writes data/final/train_balanced.csv, where the real fraudulent postings are repeated so both verdicts are about equal.
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ANSWER = re.compile(r"Verdict: (Fraudulent|Legitimate)\nRisk: (High|Medium|Low)\nReasons:\n(?:- .+\n?){2,4}")
INSTRUCTION = pd.read_csv(ROOT / "data" / "seed" / "train_seed.csv", nrows=1)["prompt"][0].split("Posting:\n")[0] + "Posting:\n"


def check(answer, label=None):
    match = ANSWER.fullmatch((answer or "").strip())
    if not match:
        return "bad format"
    if label and match.group(1) != label:
        return "verdict differs from label"
    if (match.group(2) == "Low") != (match.group(1) == "Legitimate"):
        return "risk does not fit verdict"
    return ""


def read(name):
    with open(ROOT / "data" / "adapted" / f"{name}.jsonl", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def main():
    rows = []
    adapted = read("full") + (read("more") if (ROOT / "data" / "adapted" / "more.jsonl").exists() else [])
    for row in adapted:
        rows.append({"id": row["id"], "source": "public postings + Adaptive Data", "prompt": row["prompt"],
                     "completion": (row["enhanced_completion"] or "").strip(), "problem": check(row["enhanced_completion"], row["label"])})
    invented = ROOT / "data" / "adapted" / "invent.jsonl"
    if invented.exists():
        for index, row in enumerate(read("invent")):
            posting = (row["enhanced_prompt"] or "").strip()
            rows.append({"id": f"invent-{index}", "source": "Invent a Dataset", "prompt": INSTRUCTION + posting,
                         "completion": (row["enhanced_completion"] or "").strip(),
                         "problem": check(row["enhanced_completion"]) or ("posting too short" if len(posting) < 150 else "")})
    table = pd.DataFrame(rows)
    out = ROOT / "data" / "final"
    out.mkdir(parents=True, exist_ok=True)
    table[table["problem"] != ""].to_csv(out / "dropped.csv", index=False)
    kept = table[table["problem"] == ""].drop_duplicates("prompt").sample(frac=1, random_state=3)
    kept[["id", "source", "prompt", "completion"]].to_csv(out / "train.csv", index=False)
    kept["verdict"] = kept["completion"].str.extract(r"Verdict: (\w+)")
    # balanced file: the real fraudulent postings are repeated until both verdicts are about equal
    real_fraud = kept[(kept["verdict"] == "Fraudulent") & (kept["source"] != "Invent a Dataset")]
    repeats = max(round(((kept["verdict"] == "Legitimate").sum() - (kept["verdict"] == "Fraudulent").sum()) / len(real_fraud)), 0)
    balanced = pd.concat([kept] + [real_fraud] * repeats).sample(frac=1, random_state=11)
    balanced[["id", "source", "prompt", "completion"]].to_csv(out / "train_balanced.csv", index=False)
    print("balanced", len(balanced), balanced["verdict"].value_counts().to_dict(), "| real fraudulent rows repeated", repeats, "extra times")
    print("kept", len(kept), "dropped", (table["problem"] != "").sum())
    print(kept.groupby(["source", "verdict"]).size().to_string())
    print(table[table["problem"] != ""]["problem"].value_counts().to_string())


if __name__ == "__main__":
    main()
