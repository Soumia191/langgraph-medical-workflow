"""Outils patient : poser des questions et enregistrer les réponses."""

from __future__ import annotations

from typing import Any

# Banque de questions d'orientation (non diagnostiques)
QUESTION_TEMPLATES = [
    "Depuis combien de temps ressentez-vous ces symptômes ?",
    "Les symptômes sont-ils apparus brutalement ou progressivement ?",
    "Avez-vous de la fièvre ou des frissons ?",
    "Ressentez-vous une douleur ? Si oui, pouvez-vous la localiser ?",
    "Avez-vous d'autres symptômes associés (nausées, essoufflement, fatigue) ?",
]

RED_FLAG_KEYWORDS = {
    "difficulté à respirer",
    "essoufflement sévère",
    "douleur thoracique",
    "perte de connaissance",
    "saignement abondant",
    "confusion",
    "lèvres bleues",
    "convulsions",
}


def detect_red_flags(text: str) -> list[str]:
    """Détecte des signaux d'alerte dans le texte (orientation uniquement)."""
    lowered = text.lower()
    return [flag for flag in RED_FLAG_KEYWORDS if flag in lowered]


def generate_question(question_index: int, symptoms: str) -> str:
    """Génère la question n° (index 0-4) en contextualisant légèrement."""
    base = QUESTION_TEMPLATES[question_index % len(QUESTION_TEMPLATES)]
    if question_index == 0 and symptoms:
        lowered = f"{base[0].lower()}{base[1:]}"
        if len(symptoms) > 20:
            return f"Concernant votre description (« {symptoms[:80]}... »), {lowered}"
        return f"Concernant votre description, {lowered}"
    return base


def ask_patient(
    question: str,
    answer: str | None,
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    Outil ask_patient : pose une question et enregistre la réponse.

    Entrée : question (+ réponse si fournie)
    Sortie : mise à jour de l'état avec question_count incrémenté.
    """
    question_count = state.get("question_count", 0)
    questions_asked: list[str] = list(state.get("questions_asked", []))
    patient_answers: list[str] = list(state.get("patient_answers", []))

    if answer is None or answer.strip() == "":
        return {
            "pending_question": question,
            "phase": "collecting",
            "next": "diagnostic_agent",
        }

    questions_asked.append(question)
    patient_answers.append(answer.strip())
    question_count += 1

    return {
        "question_count": question_count,
        "questions_asked": questions_asked,
        "patient_answers": patient_answers,
        "pending_question": "",
        "phase": "collecting" if question_count < 5 else "interim",
    }
