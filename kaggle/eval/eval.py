"""Run a model on postings and save its answers.

No adapter in the inputs = the base model is scored; a folder with adapter_config.json = base + trained adapter.
The adapter was trained on the full Qwen3_5ForConditionalGeneration class, so the base is loaded with that class;
the script stops if any trained weight fails to attach.
"""
import glob
import os
import subprocess
import sys

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "transformers", "peft", "accelerate"], check=True)

import pandas as pd
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer

BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen3.5-2B")
BATCH = 8
adapters = glob.glob("/kaggle/input/**/adapter_config.json", recursive=True)
ADAPTER = os.path.dirname(adapters[0]) if adapters else ""
test = pd.read_csv(glob.glob("/kaggle/input/**/test.csv", recursive=True)[0])

tokenizer = AutoTokenizer.from_pretrained(ADAPTER or BASE)
tokenizer.padding_side = "left"
model = AutoModelForImageTextToText.from_pretrained(BASE, torch_dtype=torch.bfloat16, device_map="auto")
if ADAPTER:
    from peft import PeftModel
    from safetensors import safe_open
    model = PeftModel.from_pretrained(model, ADAPTER)
    with safe_open(os.path.join(ADAPTER, "adapter_model.safetensors"), "pt") as saved:
        saved_keys = {key.replace(".lora_A.weight", ".lora_A.default.weight").replace(".lora_B.weight", ".lora_B.default.weight") for key in saved.keys()}
    loaded_keys = {key for key in model.state_dict() if "lora_" in key}
    if saved_keys != loaded_keys:
        raise SystemExit(f"Adapter did not attach: {len(saved_keys - loaded_keys)} saved weights have no place, {len(loaded_keys - saved_keys)} model LoRA weights are empty")
    lora_b = [value.float().abs().sum().item() for key, value in model.state_dict().items() if "lora_B" in key]
    print("adapter attached:", len(loaded_keys), "weights; non-zero lora_B layers:", sum(v > 0 for v in lora_b), "of", len(lora_b), flush=True)
model.eval()


def chat(prompt):
    message = [{"role": "user", "content": prompt}]
    try:
        return tokenizer.apply_chat_template(message, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return tokenizer.apply_chat_template(message, tokenize=False, add_generation_prompt=True)


FRAUD_TOKEN = tokenizer.encode(" Fraudulent", add_special_tokens=False)[0]
LEGIT_TOKEN = tokenizer.encode(" Legitimate", add_special_tokens=False)[0]
order = sorted(range(len(test)), key=lambda i: len(test["prompt"][i]))
answers = [""] * len(test)
fraud_probability = [0.0] * len(test)
for start in range(0, len(order), BATCH):
    rows = order[start:start + BATCH]
    inputs = tokenizer([chat(test["prompt"][i]) for i in rows], return_tensors="pt", padding=True).to(model.device)
    with torch.no_grad():
        output = model.generate(**inputs, max_new_tokens=220, do_sample=False)
    for i, tokens in zip(rows, output):
        answers[i] = tokenizer.decode(tokens[inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
    # probability the answer starts with "Verdict: Fraudulent" (used as the risk score)
    forced = tokenizer([chat(test["prompt"][i]) + "Verdict:" for i in rows], return_tensors="pt", padding=True).to(model.device)
    with torch.no_grad():
        logits = model(**forced).logits[:, -1, [FRAUD_TOKEN, LEGIT_TOKEN]].float()
    for i, pair in zip(rows, torch.softmax(logits, dim=-1)[:, 0].tolist()):
        fraud_probability[i] = round(pair, 4)
    print(start, fraud_probability[rows[0]], repr(answers[rows[0]][:100]), flush=True)

test["answer"] = answers
test["predicted"] = test["answer"].str.extract(r"Verdict:\s*(Fraudulent|Legitimate)", expand=False).fillna("no verdict")
test["fraud_probability"] = fraud_probability
test[["id", "label", "predicted", "fraud_probability", "answer"]].to_csv("/kaggle/working/answers.csv", index=False)
print("model:", BASE, "| adapter:", ADAPTER or "none")
print(pd.crosstab(test["label"], test["predicted"]))
print("accuracy:", round((test["label"] == test["predicted"]).mean(), 4))
