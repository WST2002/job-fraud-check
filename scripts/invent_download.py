"""Wait for the Invent a Dataset run and download it to data/adapted/invent.jsonl."""
import json
import os
from pathlib import Path

from adaption import Adaption

ROOT = Path(__file__).resolve().parent.parent
client = Adaption(api_key=Path(os.path.expanduser("~/.adaption/key.txt")).read_text().strip())
dataset_id = json.loads((ROOT / "data" / "state_invent.json").read_text())["dataset_id"]
print("Status:", client.datasets.wait_for_completion(dataset_id, timeout=7200).status)
out = ROOT / "data" / "adapted" / "invent.jsonl"
out.parent.mkdir(parents=True, exist_ok=True)
client.datasets.download(dataset_id, file_format="jsonl").write_to_file(str(out))
print("Downloaded to", out)
