"""Client MCP pour enrichir l'orientation clinique préliminaire."""

from __future__ import annotations

import json
import os
from typing import Any

# Serveur MCP local par défaut (stdio)
MCP_SERVER_SCRIPT = os.environ.get(
    "MCP_SERVER_SCRIPT",
    os.path.join(
        os.path.dirname(__file__),
        "..",
        "..",
        "..",
        "mcp_server",
        "server.py",
    ),
)


async def call_mcp_enrich_symptoms(symptoms: str) -> dict[str, Any]:
    """
    Appelle l'outil MCP `enrich_clinical_context` pour contextualiser les symptômes.

    Retourne un dict avec category, hints, red_flag_check.
  En cas d'échec MCP, fallback local.
    """
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        script_path = os.path.abspath(MCP_SERVER_SCRIPT)
        server_params = StdioServerParameters(
            command="python",
            args=[script_path],
            env=None,
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    "enrich_clinical_context",
                    arguments={"symptoms": symptoms},
                )
                if result.content:
                    text = result.content[0].text
                    return json.loads(text)
    except Exception:
        pass

    return _local_enrich(symptoms)


def enrich_symptoms_sync(symptoms: str) -> dict[str, Any]:
    """Version synchrone pour les nœuds LangGraph."""
    import asyncio

    try:
        return asyncio.run(call_mcp_enrich_symptoms(symptoms))
    except Exception:
        return _local_enrich(symptoms)


def _local_enrich(symptoms: str) -> dict[str, Any]:
    """Fallback si le serveur MCP n'est pas disponible."""
    lowered = symptoms.lower()
    category = "general"
    if any(w in lowered for w in ("toux", "gorge", "respir", "nez")):
        category = "respiratory"
    elif any(w in lowered for w in ("douleur", "mal")):
        category = "pain"
    elif any(w in lowered for w in ("fatigue", "léger")):
        category = "benign"

    hints = {
        "respiratory": "Surveiller fièvre, dyspnée, durée des symptômes.",
        "pain": "Noter intensité, localisation, facteurs aggravants.",
        "benign": "Évolution habituellement favorable avec repos.",
        "general": "Collecter durée, intensité et signes associés.",
    }

    return {
        "category": category,
        "hints": hints.get(category, hints["general"]),
        "red_flag_check": any(
            w in lowered
            for w in (
                "difficulté à respirer",
                "douleur thoracique",
                "perte de connaissance",
                "saignement",
            )
        ),
        "source": "local_fallback",
    }
