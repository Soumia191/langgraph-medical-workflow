"""Nœud PhysicianReview — Human-in-the-Loop (interruption)."""

from __future__ import annotations

from langchain_core.messages import HumanMessage
from langgraph.types import interrupt

from backend.app.state import GraphState


def physician_review_node(state: GraphState) -> dict:
    """
    Interrompt l'exécution et attend la validation du médecin.

    Au resume, `interrupt` renvoie le traitement / instructions saisis.
    """
    treatment = interrupt(
        {
            "kind": "physician_review",
            "diagnostic_summary": state.get("diagnostic_summary", ""),
            "interim_care": state.get("interim_care", ""),
        }
    )

    return {
        "physician_treatment": str(treatment),
        "phase": "report",
        "next": "report_agent",
        "messages": [
            HumanMessage(
                content=f"Validation médecin reçue : {str(treatment)[:200]}..."
            )
        ],
    }
