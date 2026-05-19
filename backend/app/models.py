"""Modèles Pydantic — sorties JSON structurées (bonus)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PatientAnswer(BaseModel):
    question: str
    answer: str


class InterimCareRecommendation(BaseModel):
    recommendation: str = Field(..., description="Recommandation intermédiaire")
    measures: list[str] = Field(default_factory=list)
    urgency_note: str | None = None


class ClinicalOrientationReport(BaseModel):
    thread_id: str
    symptoms: str
    questions_and_answers: list[PatientAnswer]
    diagnostic_summary: str
    interim_care: InterimCareRecommendation | str
    physician_treatment: str
    red_flags: list[str] = Field(default_factory=list)
    disclaimer: str = Field(
        default="Ce système ne remplace pas une consultation médicale."
    )
