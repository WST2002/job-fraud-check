"""AutoScientist: train a small model on data/final/train.csv.

Usage:
  python scripts/train.py plan <model>                       # upload the final file once + recommended hyperparameters (free)
  python scripts/train.py train <run> <model> [data=<name>] [key=value...]  # launch a run on data/final/<name>.csv (default train); other pairs override hyperparameters
  python scripts/train.py status <run>                        # poll once; saves data/final/autoscientist_<run>.json when finished
  python scripts/train.py download <run>                      # unpack the best checkpoint to checkpoint/<run>/
State: data/state_train.json (dataset_id, runs: {<run>: experiment_id}).
"""
import json
import os
import sys
import tarfile
import time
from pathlib import Path

import zstandard
from adaption import Adaption

ROOT = Path(__file__).resolve().parent.parent
client = Adaption(api_key=Path(os.path.expanduser("~/.adaption/key.txt")).read_text().strip())
STATE = ROOT / "data" / "state_train.json"


def state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save(**values):
    STATE.write_text(json.dumps({**state(), **values}, indent=2))


def dataset_id(name="train"):
    key = "dataset_id" if name == "train" else f"dataset_id_{name}"
    if key not in state():
        uploaded = client.datasets.upload_file(str(ROOT / "data" / "final" / f"{name}.csv"), name=f"job-fraud-check-{name}",
                                               processing_mode="raw", column_mapping={"prompt": "prompt", "completion": "completion"})
        while client.datasets.get_status(uploaded.dataset_id).status != "succeeded":
            time.sleep(5)
        save(**{key: uploaded.dataset_id})
    return state()[key]


def plan(model):
    print(json.dumps(client.autoscientist.recommend_hyperparams(dataset_id=dataset_id(), model=model).model_dump(mode="json"), indent=2))


def number(text):
    try:
        return int(text) if text.isdigit() else float(text)
    except ValueError:
        return text


def train(run_name, model, *overrides):
    runs = state().get("runs", {})
    if run_name in runs:
        raise SystemExit(f"Already launched: {runs[run_name]} (use status {run_name})")
    hyperparams = {key: number(value) for key, value in (pair.split("=") for pair in overrides)}
    data = hyperparams.pop("data", "train")
    extra = {"hyperparams": hyperparams} if hyperparams else {}
    run = client.autoscientist.create(dataset_id=dataset_id(data), model=model, training_method="instruction", data_format="instruction",
                                      max_iterations=3, target_win_rate=0.9, **extra)
    save(runs={**runs, run_name: run.id})
    print(run_name, run.id, run.status, data, hyperparams)


def status(run_name):
    run = client.autoscientist.get(state()["runs"][run_name])
    print(run_name, run.status, "iterations", run.iterations_completed, "best_win_rate", run.best_win_rate, "error", run.error)
    if run.status in ("succeeded", "failed", "cancelled"):
        (ROOT / "data" / "final" / f"autoscientist_{run_name}.json").write_text(json.dumps(run.model_dump(mode="json"), indent=2, ensure_ascii=False))


def download(run_name):
    out = ROOT / "checkpoint" / run_name
    out.mkdir(parents=True, exist_ok=True)
    archive = out / "best-checkpoint.tgz"
    with client.autoscientist.with_streaming_response.download(state()["runs"][run_name]) as response:
        response.stream_to_file(str(archive))
    with open(archive, "rb") as handle, zstandard.ZstdDecompressor().stream_reader(handle) as reader, tarfile.open(fileobj=reader, mode="r|") as tar:
        tar.extractall(out, filter="data")
    print("unpacked to", out)


if __name__ == "__main__":
    {"plan": plan, "train": train, "status": status, "download": download}[sys.argv[1]](*sys.argv[2:])
