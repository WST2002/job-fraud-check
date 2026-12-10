"""Adaptive Data run: turns label-only rows into the answer format (verdict, risk, reasons grounded in the posting).

Usage: python scripts/adapt.py estimate|run|download <name> [rows]
<name> picks the state file data/state_<name>.json and the seed data/seed/train_seed_<name>.csv when it exists; [rows] limits the upload to a balanced sample (pilot).
"""
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
from adaption import Adaption

ROOT = Path(__file__).resolve().parent.parent
client = Adaption(api_key=Path(os.path.expanduser("~/.adaption/key.txt")).read_text().strip())

BLUEPRINT = """You are a fraud analyst who reviews job and internship postings for students and job seekers.
The prompt holds one posting. The "label" context column is the checked ground truth for that posting: Fraudulent or Legitimate. Never contradict it.
Write the completion in exactly this format and nothing else:
Verdict: <the label, exactly Fraudulent or Legitimate>
Risk: <High or Medium when the label is Fraudulent; Low when the label is Legitimate>
Reasons:
- <reason>
- <reason>
Rules:
1. Give 2 to 4 reasons. Each reason is one short plain sentence a student can understand.
2. Every reason must point to something that is really in this posting (a phrase, a missing detail, the salary, the contact method, the company description). Never invent facts that are not in the posting.
3. For a Fraudulent posting, name the warning signs you can see, for example: asks for money or bank details, pay that is too high for the work, no real company details, vague duties, contact only by personal email or chat app, pressure to act fast, poor or copied text, requirements that do not match the role. Use Risk: High when several clear signs are present, Risk: Medium when the signs are subtle.
4. For a Legitimate posting, name what makes it look genuine, for example: a specific role and duties, a described company, realistic requirements and pay, a normal application process.
5. Do not change, shorten or rewrite the prompt. Do not add advice, greetings or any text outside the format. No markdown bold."""


def dataset_id(name, rows):
    state = ROOT / "data" / f"state_{name}.json"
    if state.exists():
        return json.loads(state.read_text())["dataset_id"]
    named = ROOT / "data" / "seed" / f"train_seed_{name}.csv"
    seed = pd.read_csv(named if named.exists() else ROOT / "data" / "seed" / "train_seed.csv")
    if rows:
        seed = pd.concat([part.head(rows // 2) for _, part in seed.groupby("label")])
    path = ROOT / "data" / "seed" / f"upload_{name}.csv"
    seed.to_csv(path, index=False)
    uploaded = client.datasets.upload_file(str(path)).dataset_id
    while True:
        status = client.datasets.get_status(uploaded)
        if status.status == "failed":
            raise RuntimeError(f"Upload failed: {status.error_data}")
        if status.row_count is not None:
            print("Imported rows:", status.row_count)
            break
        time.sleep(5)
    state.write_text(json.dumps({"dataset_id": uploaded}))
    return uploaded


def main(mode, name, rows=None):
    ds = dataset_id(name, int(rows) if rows else None)
    print("dataset_id:", ds)
    if mode != "download":
        config = dict(column_mapping={"prompt": "prompt", "completion": "completion", "context": ["label"]},
                      recipe_specification={"recipes": {"deduplication": True, "prompt_rephrase": False}},
                      brand_controls={"blueprint": BLUEPRINT},
                      job_specification={"max_rows": client.datasets.get_status(ds).row_count})
        estimate = client.datasets.adapt(ds, estimate=True, **config)
        print("Estimated credits:", estimate.estimated_credits_consumed)
        if mode == "estimate":
            return
        print("Run started:", client.datasets.adapt(ds, **config).run_id)
    print("Status:", client.datasets.wait_for_completion(ds, timeout=7200).status)
    out = ROOT / "data" / "adapted" / f"{name}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    client.datasets.download(ds, file_format="jsonl").write_to_file(str(out))
    print("Downloaded to", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
