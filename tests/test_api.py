"""Tests d'intégration FastAPI."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.api import app  # noqa: E402

client = TestClient(app)

ANSWERS = [
    "3 jours",
    "Progressif",
    "Fièvre 37.5",
    "Toux",
    "Fatigue",
]


def test_api_full_flow():
    r = client.post("/sessions/start")
    assert r.status_code == 200
    thread_id = r.json()["thread_id"]

    r = client.post(
        "/consultation/start",
        json={"thread_id": thread_id, "symptoms": "Toux et mal de gorge"},
    )
    assert r.status_code == 200
    state = r.json()

    for ans in ANSWERS:
        if state.get("final_report"):
            break
        if state.get("diagnostic_summary") and state.get("interrupted"):
            break
        if not state.get("interrupted"):
            break
        r = client.post(
            "/consultation/resume",
            json={"thread_id": thread_id, "patient_answer": ans},
        )
        assert r.status_code == 200
        state = r.json()

    assert state.get("question_count") == 5 or state.get("diagnostic_summary")

    r = client.post(
        "/consultation/resume",
        json={
            "thread_id": thread_id,
            "physician_treatment": "Surveillance à domicile.",
        },
    )
    assert r.status_code == 200

    r = client.get(f"/consultation/{thread_id}/report")
    assert r.status_code == 200
    assert "Ce système ne remplace pas" in r.json()["final_report"]
