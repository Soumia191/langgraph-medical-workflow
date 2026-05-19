"""Nœud Supervisor — contrôle les transitions du workflow."""

from __future__ import annotations

from typing import Literal

from backend.app.state import GraphState


def supervisor_node(state: GraphState) -> dict:
    """Décide de la prochaine étape selon l'état courant."""
    phase = state.get("phase", "collecting")
    question_count = state.get("question_count", 0)
    diagnostic_summary = state.get("diagnostic_summary", "")
    physician_treatment = state.get("physician_treatment", "")
    final_report = state.get("final_report", "")

    if final_report or phase == "done":
        return {"next": "FINISH", "phase": "done"}

    if physician_treatment and not final_report:
        return {"next": "report_agent", "phase": "report"}

    if diagnostic_summary and interim_care_ok(state) and not physician_treatment:
        return {"next": "physician_review", "phase": "physician"}

    if question_count < 5 or not diagnostic_summary:
        return {"next": "diagnostic_agent", "phase": phase}

    if diagnostic_summary and not physician_treatment:
        return {"next": "physician_review", "phase": "physician"}

    return {"next": "diagnostic_agent", "phase": phase}


def interim_care_ok(state: GraphState) -> bool:
    return bool(state.get("interim_care"))


def route_supervisor(
    state: GraphState,
) -> Literal["diagnostic_agent", "physician_review", "report_agent", "__end__"]:
    nxt = state.get("next", "diagnostic_agent")
    if nxt == "FINISH":
        return "__end__"
    if nxt in ("diagnostic_agent", "physician_review", "report_agent"):
        return nxt  # type: ignore[return-value]
    return "diagnostic_agent"
