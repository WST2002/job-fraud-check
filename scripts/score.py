"""Score a model's answers on the held-out postings.

Usage: python scripts/score.py <answers.csv> [more answers.csv ...]
Held-out postings whose description text also appears in a training posting (same text under another title or
location) are left out of the score; their ids are written to data/seed/test_overlap_ids.txt.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def text_keys(prompt):
    body = re.sub(r"\W+", "", prompt.split("Posting:\n")[-1].split("Description:")[-1].lower())
    return {body[:120], body[200:320]} - {""}


def overlap_ids():
    train = pd.read_csv(ROOT / "data" / "final" / "train.csv")
    test = pd.read_csv(ROOT / "data" / "seed" / "test.csv")
    seen = set().union(*train["prompt"].map(text_keys))
    ids = sorted(test[test["prompt"].map(lambda p: bool(text_keys(p) & seen))]["id"])
    (ROOT / "data" / "seed" / "test_overlap_ids.txt").write_text("\n".join(ids))
    return set(ids)


def main(paths):
    left_out = overlap_ids()
    for path in paths:
        answers = pd.read_csv(path)
        answers = answers[~answers["id"].isin(left_out)]
        fraud = answers["label"] == "Fraudulent"
        flagged = answers["predicted"] == "Fraudulent"
        caught, missed, false_alarm = (fraud & flagged).sum(), (fraud & ~flagged).sum(), (~fraud & flagged).sum()
        in_format = answers["answer"].str.fullmatch(r"Verdict: (Fraudulent|Legitimate)\nRisk: (High|Medium|Low)\nReasons:\n(- .+\n?){2,4}").sum()
        print(f"\n{path}\npostings scored: {len(answers)} ({fraud.sum()} fraudulent, {(~fraud).sum()} legitimate; {len(left_out)} left out for overlap)")
        print(f"accuracy {(answers['label'] == answers['predicted']).mean():.3f} | fraud caught {caught}/{fraud.sum()} (recall {caught / fraud.sum():.3f}) | "
              f"false alarms {false_alarm}/{(~fraud).sum()} | precision {caught / max(caught + false_alarm, 1):.3f} | missed {missed} | answers in exact format {in_format}/{len(answers)}")


if __name__ == "__main__":
    main(sys.argv[1:])
