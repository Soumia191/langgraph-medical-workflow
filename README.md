# Système multi-agents médical avec LangGraph

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![LangGraph](https://img.shields.io/badge/LangGraph-workflow-teal.svg)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-API-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-red.svg)](https://streamlit.io/)

Projet académique simulant un **workflow d'orientation clinique préliminaire** (non diagnostique) via un graphe LangGraph multi-agents, une API FastAPI, un frontend Streamlit et un serveur MCP.

> **Ce système ne remplace pas une consultation médicale.**

📄 Rapport de soutenance : [`RAPPORT.md`](RAPPORT.md) · Guide GitHub : [`GITHUB.md`](GITHUB.md)

> **Avertissement éthique** : Ce système ne remplace pas une consultation médicale. Il produit une orientation clinique préliminaire et une recommandation intermédiaire à des fins pédagogiques uniquement.

---

## Architecture

```mermaid
flowchart LR
    START --> Supervisor
    Supervisor --> DiagnosticAgent
    DiagnosticAgent -->|ask_patient x5| Supervisor
    DiagnosticAgent -->|recommend_interim_care| Supervisor
    Supervisor --> PhysicianReview
    PhysicianReview -.->|interrupt HITL| Supervisor
    Supervisor --> ReportAgent
    ReportAgent --> Supervisor
    Supervisor --> END
```

| Agent | Rôle |
|--------|------|
| **Supervisor** | Contrôle les transitions (`next`) |
| **DiagnosticAgent** | 5 questions, synthèse, recommandation intermédiaire + MCP |
| **PhysicianReview** | Human-in-the-Loop (interruption) |
| **ReportAgent** | Rapport final structuré + disclaimer |

---

## Structure du projet

```
.
├── backend/app/
│   ├── graph.py              # Graphe LangGraph
│   ├── state.py              # MedicalState (TypedDict)
│   ├── api.py                # Endpoints FastAPI
│   ├── models.py             # Pydantic (bonus)
│   ├── nodes/                # supervisor, diagnostic, physician, report
│   └── tools/                # patient_tools, care_tools, mcp_client
├── mcp_server/server.py        # Serveur MCP (enrich_clinical_context)
├── frontend/app.py           # Application Streamlit
├── tests/                    # 3 scénarios + API
├── langgraph.json            # LangGraph Studio
├── requirements.txt
└── docker-compose.yml
```

---

## Installation

### Prérequis

- Python 3.11+
- pip

### Étapes

```powershell
cd "Système multi-agents médical"
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Toujours utiliser python -m pip (évite WinError 32 sur pip.exe)
python -m pip install --upgrade pip --default-timeout=600
python -m pip install -r requirements.txt --default-timeout=600 --retries 10
```

**Connexion lente ou pip cassé ?** Fermez tous les terminaux utilisant `.venv`, puis :

```powershell
powershell -ExecutionPolicy Bypass -File scripts\fix_venv.ps1
```

Si `mcp` ou `streamlit` échouent (timeout), relancez uniquement :

```powershell
python -m pip install mcp streamlit --default-timeout=600 --retries 10
```

Copiez `.env.example` vers `.env` si besoin.

---

## Lancement

### 1. Backend FastAPI

```bash
set PYTHONPATH=.   # Windows CMD
# export PYTHONPATH=.   # Linux/macOS

uvicorn backend.app.api:app --reload --host 127.0.0.1 --port 8000
```

Documentation interactive : http://127.0.0.1:8000/docs

### 2. Frontend Streamlit (OrientClinic)

```bash
set API_URL=http://127.0.0.1:8000
set PYTHONPATH=.
streamlit run frontend/app.py
```

Interface personnalisée : http://localhost:8501

### 3. Serveur MCP (optionnel, test manuel)

```bash
python mcp_server/server.py
```

Le client MCP (`backend/app/tools/mcp_client.py`) est appelé automatiquement par `DiagnosticAgent` avec repli local si le serveur n'est pas joignable.

### 4. LangGraph Studio

```bash
pip install langgraph-cli
langgraph dev
```

Le fichier `langgraph.json` pointe vers `backend/app/graph.py:graph`. Vous y verrez les nœuds, les interruptions (`interrupt_before: physician_review`) et les mises à jour d'état.

### 5. Docker

```bash
docker compose up --build
```

- API : http://localhost:8000  
- Streamlit : http://localhost:8501  

---

## Endpoints API

| Méthode | Route | Description |
|---------|-------|-------------|
| POST | `/sessions/start` | Crée un `thread_id` |
| POST | `/consultation/start` | Démarre avec symptômes |
| POST | `/consultation/resume` | Réponse patient ou validation médecin |
| GET | `/consultation/{thread_id}` | État courant |
| GET | `/consultation/{thread_id}/report` | Rapport final |

---

## Tests

```bash
set PYTHONPATH=.
pytest tests/ -v
```

Scénarios couverts :

1. Cas respiratoire simple  
2. Cas avec signaux d'alerte (red flags)  
3. Cas bénin  

Vérifications : 5 questions, recommandation intermédiaire, étape médecin, rapport avec disclaimer.

---

## État partagé (`MedicalState`)

Champs principaux : `messages`, `next`, `question_count`, `interim_care`, `diagnostic_summary`, `physician_treatment`, `final_report`.

---

## Licence & usage

Projet académique — ne pas déployer comme dispositif médical réel sans validation réglementaire et clinique.
