"""Job Fraud Check demo: the trained model and the rule checks behind one page."""
import asyncio
import html
import json
import os
import re
import sys
import time

import gradio as gr
import spaces
import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "backend"))

from app.seed import SAMPLES  # noqa: E402
from app.services import model_client, policy  # noqa: E402
from posting_guard import NOT_A_POSTING, looks_like_posting  # noqa: E402

BASE = "Qwen/Qwen3.5-2B"
ADAPTER = os.path.join(HERE, "adapter")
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
FLAG_FROM = 0.5
BLOCK_FROM = 0.8
GENERATE_ATTEMPTS = 6

tokenizer = AutoTokenizer.from_pretrained(ADAPTER)
model = AutoModelForImageTextToText.from_pretrained(BASE, dtype=torch.bfloat16)
model = PeftModel.from_pretrained(model, ADAPTER, torch_device="cpu").merge_and_unload()
model.eval()
model.to("cuda")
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


@spaces.GPU(duration=25)
def model_check(text):
    inputs = tokenizer(build_prompt(text), return_tensors="pt").to("cuda")
    # the first GPU calls after start can fail while the GPU kernels are still being tuned, so a failed call is repeated
    for attempt in range(GENERATE_ATTEMPTS):
        try:
            with torch.no_grad():
                output = model.generate(**inputs, max_new_tokens=220, do_sample=False, output_scores=True, return_dict_in_generate=True)
            break
        except Exception:
            if attempt == GENERATE_ATTEMPTS - 1:
                raise
    pair = output.scores[0][0, [FRAUD_TOKEN, LEGIT_TOKEN]].float()
    probability = torch.softmax(pair, dim=-1)[0].item()
    answer = tokenizer.decode(output.sequences[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    level = "high" if probability >= BLOCK_FROM else "medium" if probability >= FLAG_FROM else "low"
    reasons = []
    for line in answer.split("Reasons:")[-1].splitlines():
        detail = line.strip().lstrip("-• ").strip()
        if detail:
            reason = {"code": "model", "label": "Model finding", "detail": detail}
            spans = quoted_spans(detail, text)
            if spans:
                reason["spans"] = spans
            reasons.append(reason)
    return {"verdict": {"high": "block", "medium": "flag", "low": "allow"}[level], "risk": {"score": round(probability * 100), "level": level}, "reasons": reasons}


def check_posting(text: str) -> dict:
    """The model API contract of serve/app.py: verdict, risk and reasons for one posting."""
    return model_check(text) if looks_like_posting(text) else NOT_A_POSTING


async def score_posting(text):
    began = time.perf_counter()
    try:
        payload = check_posting(text)
        return model_client._parse_hosted_payload(payload, (time.perf_counter() - began) * 1000)
    except Exception as error:
        print("model call failed:", repr(error), flush=True)
        if text in SAVED_ANSWERS:
            served_saved.add(text)
            return model_client._parse_hosted_payload(SAVED_ANSWERS[text], (time.perf_counter() - began) * 1000)
        return model_client._heuristic_fallback(text, (time.perf_counter() - began) * 1000)


model_client.score_posting = score_posting

CARD = {
    "block": ("#fde8ec", "#b4123a", "High fraud risk: do not pay or share documents"),
    "flag": ("#fff4d6", "#8a5a00", "Needs a second look before you apply"),
    "allow": ("#e3f6ec", "#0b6b43", "No red flags found"),
}
SAMPLE_TITLES = [sample["title"] for sample in SAMPLES]
with open(os.path.join(HERE, "sample_answers.json"), encoding="utf-8") as saved_file:
    ANSWERS_BY_TITLE = json.load(saved_file)
SAVED_ANSWERS = {sample["input"].strip(): ANSWERS_BY_TITLE[sample["title"]] for sample in SAMPLES if sample["title"] in ANSWERS_BY_TITLE}
served_saved = set()


def highlighted(text, reasons):
    marks = sorted(((span.start, span.end, "suspicious") for reason in reasons for span in reason.spans), key=lambda mark: mark[0])
    parts, cursor = [], 0
    for start, end, label in marks:
        if start < cursor or end > len(text):
            continue
        if start > cursor:
            parts.append((text[cursor:start], None))
        parts.append((text[start:end], label))
        cursor = end
    if cursor < len(text):
        parts.append((text[cursor:], None))
    return parts


def analyze(text):
    text = (text or "").strip()
    if len(text) < 30:
        return "<p>Paste the full posting, offer message or recruiter email (at least 30 characters).</p>", [], ""
    result = asyncio.run(policy.analyze_posting(text))
    model_missing = bool(result.telemetry and result.telemetry.model_fallback)
    background, colour, headline = CARD[result.verdict]
    not_a_posting = any(reason.label == NOT_A_POSTING["reasons"][0]["label"] for reason in result.reasons)
    if not_a_posting and result.verdict == "flag":
        headline = "This does not read like a job posting"
    if model_missing and result.verdict == "allow":
        background, colour, headline = "#eef0f4", "#3a4252", "Not checked by the model yet"
    card = (
        f'<div style="background:{background};color:{colour};border-radius:14px;padding:18px 20px">'
        f'<div style="font-size:13px;font-weight:700;letter-spacing:.06em">{"RULE CHECKS ONLY" if model_missing else result.verdict.upper()}</div>'
        f'<div style="font-size:22px;font-weight:700;margin:4px 0">{headline}</div>'
        + ("" if model_missing and result.verdict == "allow" else f'<div style="font-size:16px">Risk score <b>{result.risk.score}</b> / 100</div>')
        + "</div>"
    )
    if text in served_saved:
        served_saved.discard(text)
        card += (
            '<p style="margin-top:10px"><b>Saved answer of the trained model for this sample.</b> The free GPU limit of this visitor is used up, '
            "so the model's earlier answer for this built-in sample is shown. To run the model live on any text, sign in to Hugging Face (free) and press Analyze Posting again.</p>"
        )
    if model_missing:
        card += (
            '<p style="margin-top:10px"><b>The trained model could not answer right now</b> (the free GPU queue or the daily GPU quota of this visitor). '
            "Only the rule checks ran. Press Analyze Posting again in a moment, or sign in to Hugging Face for a larger quota.</p>"
        )
    lines = []
    for reason in result.reasons:
        source = "trained model" if reason.source == "model" else "rule check" if reason.source == "rule" else reason.source
        if reason.label == NOT_A_POSTING["reasons"][0]["label"]:
            source = "input check"
        lines.append(f"- **{html.escape(reason.label)}** ({source}): {html.escape(reason.detail)}")
    if not lines:
        lines.append("The rule checks found nothing. The trained model has not read this posting yet." if model_missing else "No suspicious patterns were found.")
    return card, highlighted(text, result.reasons), "\n".join(lines)


def load_sample(title):
    return next(sample["input"] for sample in SAMPLES if sample["title"] == title)


with gr.Blocks(title="Job Fraud Check") as demo:
    gr.Markdown(
        "# Job Fraud Check\n"
        "Pick a sample posting below or paste a job or internship posting, an offer message or a recruiter email, then press Analyze Posting. You get one answer (allow, flag or block), "
        "a risk score from 0 to 100, and the reasons with the suspicious phrases highlighted.\n\n"
        "Two layers check every posting: a model trained with Adaption (Qwen3.5-2B, dataset made with Adaptive Data and "
        "Invent a Dataset, trained with AutoScientist) and rule checks for fee or UPI asks, lookalike domains, free email "
        "addresses used by \"HR\", new domains, no-interview urgency and documents asked before an offer."
    )
    with gr.Row():
        with gr.Column():
            sample = gr.Dropdown(SAMPLE_TITLES, label="Load a sample posting", value=None)
            posting = gr.Textbox(label="Posting", lines=16, placeholder="Paste the job description, email or WhatsApp message here...")
            button = gr.Button("Analyze Posting", variant="primary")
        with gr.Column():
            verdict = gr.HTML()
            phrases = gr.HighlightedText(label="Highlighted phrases", elem_id="phrases", combine_adjacent=False, show_legend=False, color_map={"suspicious": "red"})
            findings = gr.Markdown()
    sample.input(load_sample, sample, posting)
    button.click(analyze, posting, [verdict, phrases, findings])
    gr.api(check_posting, api_name="check")
    gr.Markdown("Team Stackwolfs · AI BuildFest 2026 · Problem statement 1: fraudulent job and internship posting detection")

demo.launch(css="#phrases * { word-break: normal !important; overflow-wrap: anywhere !important; }")
