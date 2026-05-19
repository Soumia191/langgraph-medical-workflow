#!/usr/bin/env python3
"""Serveur MCP — outil d'enrichissement du contexte clinique préliminaire."""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "medical-orientation-mcp",
    instructions="Outils d'orientation clinique préliminaire (non diagnostiques).",
)


@mcp.tool()
def enrich_clinical_context(symptoms: str) -> str:
    """
    Enrichit le contexte à partir des symptômes déclarés.

    Retourne une catégorie d'orientation, des pistes de collecte et un indicateur d'alerte.
    """
    lowered = symptoms.lower()
    category = "general"
    if any(w in lowered for w in ("toux", "gorge", "respir", "nez", "bronch")):
        category = "respiratory"
    elif any(
        w in lowered
        for w in (
            "difficulté à respirer",
            "essoufflement",
            "douleur thoracique",
            "perte de connaissance",
        )
    ):
        category = "urgent_signals"
    elif any(w in lowered for w in ("fatigue légère", "léger rhume", "bénin")):
        category = "benign"

    hints_map = {
        "respiratory": "Orientation respiratoire : durée, fièvre, toux productive ou sèche.",
        "urgent_signals": "Signaux potentiellement graves — prioriser évaluation médicale rapide.",
        "benign": "Profil compatible avec un épisode bénin — surveillance à domicile.",
        "general": "Collecter chronologie, intensité et symptômes associés.",
    }

    payload = {
        "category": category,
        "hints": hints_map.get(category, hints_map["general"]),
        "red_flag_check": category == "urgent_signals",
        "source": "mcp_server",
    }
    return json.dumps(payload, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
