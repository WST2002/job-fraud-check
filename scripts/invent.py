"""Invent a Dataset: India-style job and internship postings (scam and genuine) in our answer format.

Usage: python scripts/invent.py estimate|run <rows>
"""
import json
import os
import sys
from pathlib import Path

from adaption import Adaption

ROOT = Path(__file__).resolve().parent.parent
client = Adaption(api_key=Path(os.path.expanduser("~/.adaption/key.txt")).read_text().strip())

PROMPT = """Create a dataset that trains a model to check job and internship postings seen by students and freshers in India.
Each prompt is ONE realistic posting as it appears on a job portal, college placement group, LinkedIn, Telegram or WhatsApp. Write it with labelled lines: Title, Location, Salary or Stipend, Employment type, About the company, Description, Requirements, How to apply. Vary the style: some polished, some short and informal.
About half of the postings are fraudulent and half are legitimate. Mix them well.
Fraudulent postings use the tricks really seen in India, one or more per posting: a registration, training, laptop, uniform or security deposit fee; payment by UPI or QR code before joining; "no interview, direct joining"; very high pay for simple work such as data entry, typing, form filling or liking videos; a famous company name with a personal Gmail address or a chat-app number as the only contact; paid internship certificates; task-based earning schemes; asking for Aadhaar, PAN, bank account or OTP at the application stage; pressure such as "only 5 seats, pay today". Some fraudulent postings must be subtle, with only one or two weak signs.
Legitimate postings are specific and ordinary: a named role, real duties, realistic stipend or salary for India, a normal process (resume, test, interview), an official careers page or company email, no payment of any kind. Include startups, IT services, banks, manufacturing, NGOs, research labs, and roles in tech, design, marketing, finance, operations and core engineering, for internships, fresher jobs and part-time work.
Each completion is in exactly this format and nothing else:
Verdict: Fraudulent or Legitimate
Risk: High or Medium for a fraudulent posting, Low for a legitimate one
Reasons:
- 2 to 4 short plain reasons, each pointing to something that is really in that posting
Never use real personal names, real phone numbers or real email addresses; use placeholders such as [phone], [email], [link]. Everything in English, with the Indian context (rupee amounts, Indian cities, college terms)."""


def main(mode, rows):
    config = dict(dataset_prompt=PROMPT, rows=int(rows), name="india-job-internship-postings")
    estimate = client.datasets.invent(estimate=True, **config)
    print("Estimated credits:", estimate.estimated_credits, "| available:", estimate.available_credits)
    if mode == "estimate":
        return
    dataset = client.datasets.invent(**config)
    (ROOT / "data" / "state_invent.json").write_text(json.dumps({"dataset_id": dataset.id}))
    print("Invent started:", dataset.id)


if __name__ == "__main__":
    main(*sys.argv[1:])
