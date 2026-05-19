"""API FastAPI — endpoints de consultation médicale (orientation préliminaire)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command
from pydantic import BaseModel, Field

from backend.app.graph import graph

app = FastAPI(
    title="Système multi-agents médical — LangGraph",
    description=(
        "API d'orientation clinique préliminaire (projet académique). "
        "Ne remplace pas une consultation médicale."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_sessions: dict[str, dict[str, Any]] = {}


class SessionStartResponse(BaseModel):
    thread_id: str
    message: str


class ConsultationStartRequest(BaseModel):
    thread_id: str
    symptoms: str = Field(..., min_length=3, description="Description du cas / symptômes")


class ConsultationResumeRequest(BaseModel):
    thread_id: str
    patient_answer: str | None = None
    physician_treatment: str | None = None


class ConsultationStateResponse(BaseModel):
    thread_id: str
    phase: str
    question_count: int
    pending_question: str | None = None
    diagnostic_summary: str | None = None
    interim_care: str | None = None
    physician_treatment: str | None = None
    final_report: str | None = None
    interrupted: bool = False
    questions_asked: list[str] = []
    patient_answers: list[str] = []


class ReportResponse(BaseModel):
    thread_id: str
    final_report: str
    disclaimer: str = "Ce système ne remplace pas une consultation médicale."


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _extract_pending_question(snapshot) -> str | None:
    """Lit la question en attente depuis les interruptions LangGraph."""
    for intr in getattr(snapshot, "interrupts", ()) or ():
        value = intr.value if hasattr(intr, "value") else intr
        if isinstance(value, dict) and value.get("kind") == "patient_question":
            return value.get("question")
    return None


def _state_to_response(thread_id: str, values: dict) -> ConsultationStateResponse:
    snapshot = graph.get_state(_config(thread_id))
    interrupted = bool(getattr(snapshot, "interrupts", ()))
    pending = values.get("pending_question") or _extract_pending_question(snapshot)
    phase = values.get("phase", "unknown")
    if interrupted and not values.get("final_report"):
        intrs = getattr(snapshot, "interrupts", ())
        if intrs:
            first = intrs[0].value if hasattr(intrs[0], "value") else {}
            if isinstance(first, dict) and first.get("kind") == "physician_review":
                phase = "physician"
            elif isinstance(first, dict) and first.get("kind") == "patient_question":
                phase = "awaiting_patient"

    return ConsultationStateResponse(
        thread_id=thread_id,
        phase=phase,
        question_count=values.get("question_count", 0),
        pending_question=pending,
        diagnostic_summary=values.get("diagnostic_summary") or None,
        interim_care=values.get("interim_care") or None,
        physician_treatment=values.get("physician_treatment") or None,
        final_report=values.get("final_report") or None,
        interrupted=interrupted,
        questions_asked=values.get("questions_asked", []),
        patient_answers=values.get("patient_answers", []),
    )


def _ensure_session(thread_id: str) -> None:
    """
    Enregistre la session si le checkpoint LangGraph existe encore.

    Utile après un redémarrage uvicorn --reload (dict _sessions vidé).
    """
    if thread_id in _sessions:
        return
    snap = graph.get_state(_config(thread_id))
    if snap.values:
        _sessions[thread_id] = {"created": True, "restored": True}
        return
    raise HTTPException(
        status_code=404,
        detail=(
            "Session inconnue ou expirée. "
            "Le backend a peut-être été redémarré : relancez une nouvelle consultation."
        ),
    )


def _get_values(thread_id: str) -> dict:
    _ensure_session(thread_id)
    snap = graph.get_state(_config(thread_id))
    if snap.values:
        return dict(snap.values)
    raise HTTPException(404, f"Consultation {thread_id} introuvable")


def _invoke_graph(thread_id: str, inputs: dict | Command | None = None) -> dict:
    result = graph.invoke(inputs if inputs is not None else {}, _config(thread_id))
    return dict(result)


@app.get("/")
def root():
    return {
        "service": "medical-multi-agent",
        "docs": "/docs",
        "endpoints": [
            "POST /sessions/start",
            "POST /consultation/start",
            "POST /consultation/resume",
            "GET /consultation/{thread_id}",
            "GET /consultation/{thread_id}/report",
        ],
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "medical-multi-agent"}


@app.post("/sessions/start", response_model=SessionStartResponse)
def start_session():
    thread_id = str(uuid.uuid4())
    _sessions[thread_id] = {"created": True}
    return SessionStartResponse(
        thread_id=thread_id,
        message="Session créée. Utilisez POST /consultation/start pour démarrer.",
    )


@app.post("/consultation/start", response_model=ConsultationStateResponse)
def start_consultation(body: ConsultationStartRequest):
    if body.thread_id not in _sessions:
        raise HTTPException(
            status_code=404,
            detail="Session inconnue. Appelez d'abord POST /sessions/start.",
        )

    initial: dict[str, Any] = {
        "initial_symptoms": body.symptoms,
        "question_count": 0,
        "phase": "collecting",
        "patient_answers": [],
        "questions_asked": [],
        "red_flags": [],
        "messages": [],
    }
    result = _invoke_graph(body.thread_id, initial)
    return _state_to_response(body.thread_id, result)


@app.post("/consultation/resume", response_model=ConsultationStateResponse)
def resume_consultation(body: ConsultationResumeRequest):
    _ensure_session(body.thread_id)

    config = _config(body.thread_id)
    snapshot = graph.get_state(config)

    if not getattr(snapshot, "interrupts", ()):
        raise HTTPException(400, "Aucune interruption en attente pour cette consultation.")

    if body.physician_treatment is not None:
        if body.patient_answer is not None:
            raise HTTPException(400, "Envoyez soit patient_answer soit physician_treatment.")
        result = graph.invoke(Command(resume=body.physician_treatment), config)
        return _state_to_response(body.thread_id, dict(result))

    if body.patient_answer is not None:
        result = graph.invoke(Command(resume=body.patient_answer), config)
        return _state_to_response(body.thread_id, dict(result))

    raise HTTPException(400, "Fournissez patient_answer ou physician_treatment.")


@app.get("/consultation/{thread_id}", response_model=ConsultationStateResponse)
def get_consultation(thread_id: str):
    values = _get_values(thread_id)
    return _state_to_response(thread_id, values)


@app.get("/consultation/{thread_id}/report", response_model=ReportResponse)
def get_report(thread_id: str):
    values = _get_values(thread_id)
    report = values.get("final_report")
    if not report:
        raise HTTPException(400, "Rapport non encore généré. Terminez la validation médecin.")
    return ReportResponse(thread_id=thread_id, final_report=report)
