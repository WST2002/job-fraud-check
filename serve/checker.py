"""Load the trained model once and turn a posting into the answer the API returns."""
import os
import re

import torch
from peft import PeftModel
from safetensors import safe_open
from transformers import AutoModelForImageTextToText, AutoTokenizer

BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen3.5-2B")
ADAPTER = os.environ.get("ADAPTER_DIR", os.path.join(os.path.dirname(__file__), "adapter"))
INSTRUCTION = (
    "You check job and internship postings for fraud. Read the posting and answer in exactly this format:\n"
    "Verdict: Fraudulent or Legitimate\n"
    "Risk: High, Medium or Low\n"
    "Reasons:\n"
    "- one short reason per line, each pointing to something in the posting\n\n"
    "Posting:\n"
)
FIELD = re.compile(r"^(Title|Location|Description|Requirements|How to apply|About the company)\s*:", re.M)
MAX_POSTING_CHARS = 6000
# risk score (probability that the verdict is Fraudulent) at which a posting is flagged for review or blocked
FLAG_FROM = float(os.environ.get("FLAG_FROM", "0.5"))
BLOCK_FROM = float(os.environ.get("BLOCK_FROM", "0.8"))
GENERATE_ATTEMPTS = 6
WARM_UP_POSTING = "Title: Office Assistant\nDescription: Filing and data entry for a small accounting firm.\nHow to apply: Interview at our office."

tokenizer = AutoTokenizer.from_pretrained(ADAPTER)
on_gpu = torch.cuda.is_available()
model = AutoModelForImageTextToText.from_pretrained(BASE, torch_dtype=torch.bfloat16 if on_gpu else torch.float32, device_map="auto" if on_gpu else None)
model = PeftModel.from_pretrained(model, ADAPTER)
with safe_open(os.path.join(ADAPTER, "adapter_model.safetensors"), "pt") as saved:
    saved_keys = {key.replace(".lora_A.weight", ".lora_A.default.weight").replace(".lora_B.weight", ".lora_B.default.weight") for key in saved.keys()}
loaded_keys = {key for key in model.state_dict() if "lora_" in key}
if saved_keys != loaded_keys:
    raise SystemExit(f"Adapter did not attach: check ADAPTER_DIR ({len(saved_keys - loaded_keys)} saved weights have no place)")
model = model.merge_and_unload()
model.eval()

FRAUD_TOKEN = tokenizer.encode(" Fraudulent", add_special_tokens=False)[0]
LEGIT_TOKEN = tokenizer.encode(" Legitimate", add_special_tokens=False)[0]


def build_prompt(text):
    posting = text.strip()[:MAX_POSTING_CHARS]
    if not FIELD.search(posting):
        posting = "Description: " + posting
    message = [{"role": "user", "content": INSTRUCTION + posting}]
    try:
        chat = tokenizer.apply_chat_template(message, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        chat = tokenizer.apply_chat_template(message, tokenize=False, add_generation_prompt=True)
    return chat + "Verdict:"


def quoted_spans(reason, text):
    spans = []
    lowered = text.lower()
    for quote in re.findall(r"[\"'“‘]([^\"'”’]{4,})[\"'”’]", reason):
        start = lowered.find(quote.lower())
        if start >= 0:
            spans.append({"start": start, "end": start + len(quote)})
    return spans


def generate(inputs):
    # the first GPU calls after start can fail while the GPU kernels are still being tuned, so a failed call is repeated
    for attempt in range(GENERATE_ATTEMPTS):
        try:
            with torch.no_grad():
                return model.generate(**inputs, max_new_tokens=220, do_sample=False, output_scores=True, return_dict_in_generate=True)
        except Exception:
            if attempt == GENERATE_ATTEMPTS - 1:
                raise


def check(text):
    inputs = tokenizer(build_prompt(text), return_tensors="pt").to(model.device)
    output = generate(inputs)
    pair = output.scores[0][0, [FRAUD_TOKEN, LEGIT_TOKEN]].float()
    probability = torch.softmax(pair, dim=-1)[0].item()
    answer = "Verdict:" + tokenizer.decode(output.sequences[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    level = "high" if probability >= BLOCK_FROM else "medium" if probability >= FLAG_FROM else "low"
    verdict = {"high": "block", "medium": "flag", "low": "allow"}[level]
    reasons = []
    for line in answer.split("Reasons:")[-1].splitlines():
        detail = line.strip().lstrip("-• ").strip()
        if detail:
            reason = {"code": "model", "label": "Model finding", "detail": detail}
            spans = quoted_spans(detail, text)
            if spans:
                reason["spans"] = spans
            reasons.append(reason)
    return {"verdict": verdict, "risk": {"score": round(probability * 100), "level": level}, "reasons": reasons}


check(WARM_UP_POSTING)
