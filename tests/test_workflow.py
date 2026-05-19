"""
Tests des 3 scénarios académiques :
1. Cas respiratoire simple
2. Cas avec signaux d'alerte (red flags)
3. Cas bénin
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
from langgraph.types import Command

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.graph import graph  # noqa: E402

ANSWERS_GENERIC = [
    "Depuis 3 jours",
    "Progressivement",
    "Fièvre légère 37.8°C",
    "Toux sèche, pas de douleur thoracique",
    "Fatigue modérée, pas d'essoufflement",
]


def run_full_consultation(symptoms: str, answers: list[str], physician: str) -> dict:
    """Simule une consultation complète via le graphe LangGraph."""
    thread_id = f"test-{uuid.uuid4()}"
    config = {"configurable": {"thread_id": thread_id}}

    state = graph.invoke(
        {
            "initial_symptoms": symptoms,
            "question_count": 0,
            "phase": "collecting",
            "patient_answers": [],
            "questions_asked": [],
            "red_flags": [],
            "messages": [],
        },
        config,
    )

    for answer in answers:
        snap = graph.get_state(config)
        if not getattr(snap, "interrupts", ()):
            break
        state = graph.invoke(Command(resume=answer), config)

    assert state.get("question_count") == 5, f"Attendu 5 questions, obtenu {state.get('question_count')}"
    assert state.get("interim_care"), "Recommandation intermédiaire manquante"
    assert state.get("diagnostic_summary"), "Synthèse manquante"

    snap = graph.get_state(config)
    assert getattr(snap, "interrupts", ()), "Interruption médecin attendue"
    final = graph.invoke(Command(resume=physician), config)

    assert final.get("final_report"), "Rapport final manquant"
    assert "Ce système ne remplace pas une consultation médicale" in final["final_report"]
    return final


class TestScenarioRespiratory:
    def test_respiratory_simple(self):
        final = run_full_consultation(
            symptoms="Toux sèche et mal de gorge depuis 3 jours, pas de fièvre élevée",
            answers=ANSWERS_GENERIC,
            physician="Repos, hydratation, consultation si aggravation après 5 jours.",
        )
        assert final["question_count"] == 5
        assert "intermédiaire" in final.get("interim_care", "").lower()


class TestScenarioRedFlags:
    def test_red_flags(self):
        final = run_full_consultation(
            symptoms="Douleur thoracique intense et difficulté à respirer depuis 1 heure",
            answers=[
                "Depuis 1 heure",
                "Brutalement",
                "Pas de fièvre",
                "Douleur thoracique centrale",
                "Essoufflement au moindre effort",
            ],
            physician="Orientation urgente vers les urgences. Ne pas rester seul.",
        )
        assert final["question_count"] == 5
        flags = final.get("red_flags", [])
        assert flags or "urgence" in final.get("interim_care", "").lower()


class TestScenarioBenign:
    def test_benign_case(self):
        final = run_full_consultation(
            symptoms="Fatigue légère après une semaine chargée, pas d'autres symptômes",
            answers=[
                "1 semaine",
                "Progressivement",
                "Pas de fièvre",
                "Pas de douleur",
                "Sommeil insuffisant",
            ],
            physician="Repos adapté, hygiène de vie, pas de traitement spécifique nécessaire.",
        )
        assert final["question_count"] == 5
        assert final.get("final_report")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
