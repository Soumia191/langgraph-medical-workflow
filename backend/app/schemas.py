"""Modèles Pydantic — sorties JSON structurées (bonus)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PatientQA(BaseModel):
    question: str
    answer: str


class InterimCareRecommendation(BaseModel):
    recommendation: str = Field(..., description="Recommandation intermédiaire")
    red_flags: list[str] = Field(default_factory=list)


class ClinicalOrientationReport(BaseModel):
    thread_id: str
    symptoms: str
    questionnaire: list[PatientQA]
    diagnostic_summary: str
    interim_care: str
    physician_treatment: str
    disclaimer: str = "Ce système ne remplace pas une consultation médicale."

    @classmethod
    def from_state(cls, thread_id: str, state: dict) -> "ClinicalOrientationReport":
        questions = state.get("questions_asked", [])
        answers = state.get("patient_answers", [])
        qa = [
            PatientQA(question=q, answer=a)
            for q, a in zip(questions, answers, strict=False)
        ]
        return cls(
            thread_id=thread_id,
            symptoms=state.get("initial_symptoms", ""),
            questionnaire=qa,
            diagnostic_summary=state.get("diagnostic_summary", ""),
            interim_care=state.get("interim_care", ""),
            physician_treatment=state.get("physician_treatment", ""),
        )
