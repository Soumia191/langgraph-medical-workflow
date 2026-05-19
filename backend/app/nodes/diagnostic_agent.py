"""Nœud DiagnosticAgent — 5 questions, synthèse, recommandation intermédiaire."""

from __future__ import annotations

from langchain_core.messages import AIMessage
from langgraph.types import interrupt

from backend.app.state import GraphState
from backend.app.tools.care_tools import build_diagnostic_summary, recommend_interim_care
from backend.app.tools.mcp_client import enrich_symptoms_sync
from backend.app.tools.patient_tools import (
    ask_patient,
    detect_red_flags,
    generate_question,
)


def diagnostic_agent_node(state: GraphState) -> dict:
    """
    Agent diagnostic (orientation uniquement) :
    - Boucle ask_patient jusqu'à 5 questions (interrupt HITL)
    - Puis recommend_interim_care + diagnostic_summary
    """
    symptoms = state.get("initial_symptoms", "")
    question_count = state.get("question_count", 0)

    mcp_context = enrich_symptoms_sync(symptoms)
    red_flags = list(state.get("red_flags", []))
    red_flags.extend(detect_red_flags(symptoms))
    if mcp_context.get("red_flag_check"):
        red_flags.append("signal_urgent_mcp")

    updates: dict = {
        "red_flags": list(set(red_flags)),
        "mcp_context": mcp_context,
    }

    # Poser une question et attendre la réponse (Human-in-the-Loop patient)
    if question_count < 5:
        next_q = generate_question(question_count, symptoms)
        if mcp_context.get("hints"):
            next_q = f"{next_q} (Piste : {mcp_context['hints']})"

        patient_answer = interrupt(
            {
                "kind": "patient_question",
                "question": next_q,
                "question_number": question_count + 1,
                "total": 5,
            }
        )
        tool_result = ask_patient(next_q, str(patient_answer), {**state, **updates})
        updates.update(tool_result)
        updates["phase"] = "collecting"
        updates["next"] = "diagnostic_agent"
        updates["messages"] = [
            AIMessage(
                content=f"Question {updates.get('question_count', question_count)}/5 enregistrée."
            )
        ]
        return updates

    # Synthèse après 5 réponses
    if not state.get("diagnostic_summary"):
        questions = list(updates.get("questions_asked") or state.get("questions_asked", []))
        answers = list(updates.get("patient_answers") or state.get("patient_answers", []))
        summary = build_diagnostic_summary(
            symptoms, questions, answers, updates.get("red_flags", red_flags)
        )
        interim = recommend_interim_care(symptoms, answers, updates.get("red_flags", red_flags))
        updates.update(
            {
                "diagnostic_summary": summary,
                "interim_care": interim,
                "phase": "interim",
                "next": "physician_review",
                "messages": [
                    AIMessage(
                        content="Collecte terminée. Synthèse et recommandation intermédiaire générées."
                    )
                ],
            }
        )
        return updates

    updates["next"] = "physician_review"
    updates["phase"] = "interim"
    return updates
