"""Seeded sample cases behind "Load sample case"."""

from __future__ import annotations


def test_samples_are_seeded_with_realistic_email_lengths(client):
    body = client.get("/samples").json()
    assert body["success"] is True
    samples = body["data"]
    assert len(samples) >= 4
    for sample in samples:
        assert {"id", "title", "category", "input"} <= set(sample)
        assert len(sample["input"].strip()) >= 700, f"Sample {sample['id']} too short"
