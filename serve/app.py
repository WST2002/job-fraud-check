"""POST /check {"text": "..."} -> verdict, risk and reasons for one job or internship posting."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from checker import check
from posting_guard import NOT_A_POSTING, looks_like_posting

app = FastAPI(title="Job posting fraud check")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["POST", "GET"], allow_headers=["*"])


class Posting(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/check")
def check_posting(posting: Posting):
    if len(posting.text.strip()) < 30:
        raise HTTPException(status_code=422, detail="Posting text is too short: paste the full posting (at least 30 characters)")
    if not looks_like_posting(posting.text):
        return NOT_A_POSTING
    return check(posting.text)
