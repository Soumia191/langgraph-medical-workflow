"""Nœud ReportAgent — rapport final structuré."""

from __future__ import annotations

from datetime import datetime

from langchain_core.messages import AIMessage

from backend.app.state import GraphState

DISCLAIMER = (
    "Ce système ne remplace pas une consultation médicale. "
    "Il fournit une orientation clinique préliminaire à des fins pédagogiques uniquement."
)


def report_agent_node(state: GraphState) -> dict:
    """Génère le rapport final structuré."""
    symptoms = state.get("initial_symptoms", "")
    questions = state.get("questions_asked", [])
    answers = state.get("patient_answers", [])
    summary = state.get("diagnostic_summary", "")
    interim = state.get("interim_care", "")
    physician = state.get("physician_treatment", "")
    red_flags = state.get("red_flags", [])

    report = _build_final_report(
        symptoms=symptoms,
        questions=questions,
        answers=answers,
        summary=summary,
        interim=interim,
        physician=physician,
        red_flags=red_flags,
    )

    return {
        "final_report": report,
        "phase": "done",
        "next": "FINISH",
        "messages": [AIMessage(content="Rapport final généré.")],
    }


def _build_final_report(
    *,
    symptoms: str,
    questions: list[str],
    answers: list[str],
    summary: str,
    interim: str,
    physician: str,
    red_flags: list[str],
) -> str:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    sections = [
        "# Rapport d'orientation clinique préliminaire",
        f"*Généré le {ts}*",
        "",
        "## 1. Motif déclaré",
        symptoms,
        "",
        "## 2. Questionnaire (5 questions)",
    ]

    for i, (q, a) in enumerate(zip(questions, answers, strict=False), 1):
        sections.append(f"**Q{i}** : {q}")
        sections.append(f"**R{i}** : {a}")
        sections.append("")

    sections.extend(
        [
            "## 3. Synthèse clinique préliminaire",
            summary,
            "",
            "## 4. Recommandation intermédiaire",
            interim,
            "",
        ]
    )

    if red_flags:
        sections.extend(
            [
                "## 5. Signaux d'alerte identifiés",
                ", ".join(red_flags),
                "",
            ]
        )

    sections.extend(
        [
            "## 6. Intervention du médecin (Human-in-the-Loop)",
            physician or "Non renseignée",
            "",
            "## 7. Avertissement obligatoire",
            f"**{DISCLAIMER}**",
        ]
    )

    return "\n".join(sections)
