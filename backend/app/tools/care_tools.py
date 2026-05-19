"""Outils de recommandation d'orientation clinique préliminaire."""

from __future__ import annotations

from typing import Any


def recommend_interim_care(
    symptoms: str,
    answers: list[str],
    red_flags: list[str] | None = None,
) -> str:
    """
    Retourne des recommandations sûres d'orientation clinique préliminaire.

    NE constitue PAS un avis médical — repos, hydratation, surveillance.
    """
    red_flags = red_flags or []
    base = [
        "Repos et hydratation régulière.",
        "Surveillance des symptômes à domicile (température, évolution).",
        "Consulter un professionnel de santé en cas d'aggravation ou de persistance au-delà de 48-72 h.",
    ]

    if red_flags:
        urgent = (
            "⚠️ Signaux d'alerte détectés dans votre description. "
            "Orientation clinique préliminaire : consulter sans délai un service d'urgence "
            "ou appeler le numéro d'urgence local si les symptômes s'aggravent."
        )
        return f"{urgent}\n\nRecommandation intermédiaire :\n- " + "\n- ".join(base)

    combined = f"{symptoms} {' '.join(answers)}".lower()
    if any(k in combined for k in ("fièvre", "fievre", "toux", "gorge")):
        specific = "Mesures générales : repos vocal si irritation de gorge, hydratation, surveillance de la fièvre."
    elif any(k in combined for k in ("fatigue", "léger", "leger", "bénin")):
        specific = "Mesures générales : repos adapté, alimentation équilibrée, reprise progressive de l'activité."
    else:
        specific = "Mesures générales : repos, hydratation, éviter l'automédication sans avis professionnel."

    return f"Recommandation intermédiaire (orientation clinique préliminaire) :\n- {specific}\n- " + "\n- ".join(
        base
    )


def build_diagnostic_summary(
    symptoms: str,
    questions: list[str],
    answers: list[str],
    red_flags: list[str],
) -> str:
    """Synthèse clinique préliminaire (non diagnostique)."""
    lines = [
        "## Synthèse clinique préliminaire",
        "",
        f"**Motif de consultation (auto-déclaré)** : {symptoms}",
        "",
        "**Éléments recueillis (5 questions)** :",
    ]
    for i, (q, a) in enumerate(zip(questions, answers, strict=False), 1):
        lines.append(f"{i}. {q}")
        lines.append(f"   → {a}")

    if red_flags:
        lines.extend(
            [
                "",
                "**Signaux d'alerte mentionnés** : " + ", ".join(red_flags),
                "→ Orientation prioritaire vers une évaluation médicale rapide.",
            ]
        )
    else:
        lines.append("")
        lines.append(
            "**Impression d'orientation** : tableau compatible avec un épisode "
            "fonctionnel léger à modéré, sous réserve d'examen clinique humain."
        )

    lines.append("")
    lines.append(
        "*Cette synthèse est une orientation clinique préliminaire générée "
        "par un système d'aide — elle ne constitue pas un diagnostic.*"
    )
    return "\n".join(lines)
