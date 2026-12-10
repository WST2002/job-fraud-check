"""Build the seed files from the public job postings data (CC0).

Output: data/seed/train_seed.csv (id, prompt, completion, label) and data/seed/test.csv (held out, never sent to training).
Duplicated postings are removed before the split so no test posting can also be in training.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTION = ("You check job and internship postings for fraud. Read the posting and answer in exactly this format:\n"
               "Verdict: Fraudulent or Legitimate\nRisk: High, Medium or Low\nReasons:\n- one short reason per line, each pointing to something in the posting\n\nPosting:\n")
FIELDS = [("title", "Title", 150), ("location", "Location", 80), ("salary_range", "Salary", 60), ("employment_type", "Employment type", 40),
          ("required_experience", "Experience", 40), ("required_education", "Education", 60), ("industry", "Industry", 60),
          ("company_profile", "About the company", 500), ("description", "Description", 1400), ("requirements", "Requirements", 600), ("benefits", "Benefits", 300)]
TEST_PER_CLASS, TRAIN_REAL, MORE_REAL = 150, 1100, 2500


def clean(text):
    text = re.sub(r"#URL_\w+#", "[link]", str(text))
    text = re.sub(r"#EMAIL_\w+#", "[email]", text)
    text = re.sub(r"#PHONE_\w+#", "[phone]", text)
    return re.sub(r"\s+", " ", text.replace("\xa0", " ").replace("\ufffd", "'")).strip()


def posting(row):
    lines = []
    for col, label, limit in FIELDS:
        if pd.notna(row[col]) and clean(row[col]):
            value = clean(row[col])
            lines.append(f"{label}: {value[:limit]}{'...' if len(value) > limit else ''}")
    lines.append(f"Company logo shown: {'yes' if row['has_company_logo'] else 'no'}")
    return "\n".join(lines)


def text_keys(prompt):
    body = re.sub(r"\W+", "", prompt.split("Posting:\n")[-1].split("Description:")[-1].lower())
    return {body[:120], body[200:320]} - {""}


def main():
    df = pd.read_csv(ROOT / "data" / "raw" / "fake_job_postings.csv")
    df = df[df["description"].notna() & (df["description"].str.len() >= 200)]
    df["key"] = (df["title"].fillna("") + df["description"]).map(lambda t: re.sub(r"\W+", "", t.lower())[:400])
    df = df.drop_duplicates("key").sample(frac=1, random_state=42)
    fake, real = df[df["fraudulent"] == 1], df[df["fraudulent"] == 0]
    print("after cleaning: fake", len(fake), "real", len(real))
    parts = {"test": pd.concat([fake[:TEST_PER_CLASS], real[:TEST_PER_CLASS]]),
             "train_seed": pd.concat([fake[TEST_PER_CLASS:], real[TEST_PER_CLASS:TEST_PER_CLASS + TRAIN_REAL]]),
             "train_seed_more": real[TEST_PER_CLASS + TRAIN_REAL:TEST_PER_CLASS + TRAIN_REAL + MORE_REAL]}
    out = ROOT / "data" / "seed"
    out.mkdir(parents=True, exist_ok=True)
    test_text = set()
    for name, part in parts.items():
        part = part.sample(frac=1, random_state=7)
        label = part["fraudulent"].map({1: "Fraudulent", 0: "Legitimate"})
        table = pd.DataFrame({"id": "job-" + part["job_id"].astype(str), "prompt": INSTRUCTION + part.apply(posting, axis=1),
                              "completion": "Verdict: " + label, "label": label})
        if name == "test":
            test_text = set().union(*table["prompt"].map(text_keys))
        if name == "train_seed_more":  # extra genuine postings must not repeat any held-out description
            table = table[~table["prompt"].map(lambda p: bool(text_keys(p) & test_text))]
        table.to_csv(out / f"{name}.csv", index=False)
        print(name, len(table), table["label"].value_counts().to_dict(), "| prompt chars mean", int(table["prompt"].str.len().mean()), "max", table["prompt"].str.len().max())


if __name__ == "__main__":
    main()
