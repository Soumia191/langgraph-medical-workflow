"""État partagé du workflow médical multi-agents."""

from typing import Literal

from typing_extensions import TypedDict

from langgraph.graph import MessagesState


class MedicalState(TypedDict, total=False):
    """État strict du graphe LangGraph."""

    messages: list
    next: Literal[
        "diagnostic_agent",
        "physician_review",
        "report_agent",
        "FINISH",
    ]
    question_count: int
    interim_care: str
    diagnostic_summary: str
    physician_treatment: str
    final_report: str
    # Champs extension pour le flux API / patient
    thread_id: str
    initial_symptoms: str
    patient_answers: list[str]
    questions_asked: list[str]
    pending_question: str
    phase: str  # collecting | interim | physician | report | done
    red_flags: list[str]


class GraphState(MessagesState, MedicalState):
    """État combiné messages LangGraph + champs médicaux."""

    pass
