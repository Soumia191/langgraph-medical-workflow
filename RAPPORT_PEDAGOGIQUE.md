# Rapport pédagogique — Système multi-agents médical avec LangGraph

**Projet académique** · Document de soutenance  
**Objectif** : comprendre chaque étape, chaque fichier et répondre aux questions du professeur.

---

## 1. Introduction — De quoi parle le projet ?

Ce projet simule un **parcours d’orientation clinique préliminaire** (pas un diagnostic médical réel) :

1. Le patient décrit ses symptômes.
2. Un agent pose **exactement 5 questions**.
3. Le système produit une **synthèse clinique préliminaire** et une **recommandation intermédiaire**.
4. Un **médecin valide** (Human-in-the-Loop).
5. Un agent génère un **rapport final** avec un **disclaimer obligatoire**.

**Technologies** : Python, LangGraph, LangChain, FastAPI, Streamlit, MCP (Model Context Protocol).

**Message éthique à retenir** :  
> « Ce système ne remplace pas une consultation médicale. »

---

## 2. Architecture globale (vue d’ensemble)

```
┌─────────────┐     HTTP      ┌──────────────┐     LangGraph    ┌─────────────────┐
│  Streamlit  │ ────────────► │   FastAPI    │ ───────────────► │ Graphe multi-   │
│  (frontend) │               │   (api.py)   │                  │ agents          │
└─────────────┘               └──────────────┘                  └────────┬────────┘
                                                                           │
                    ┌──────────────────────────────────────────────────────┤
                    │                                                      │
              Supervisor ──► DiagnosticAgent ──► PhysicianReview ──► ReportAgent
                    ▲              │                      │                  │
                    └──────────────┴──────────────────────┴──────────────────┘
                                           (retour au Supervisor)

                    DiagnosticAgent ──► MCP Server (enrichissement contexte)
```

| Couche | Rôle |
|--------|------|
| **Frontend** | Interface utilisateur (formulaire, Q/R, médecin, rapport) |
| **API** | Pont HTTP entre l’interface et le graphe |
| **LangGraph** | Orchestration des agents et de l’état |
| **MCP** | Service externe d’enrichissement du contexte clinique |
| **Outils (tools)** | `ask_patient`, `recommend_interim_care` |

---

## 3. Workflow détaillé — Chaque étape

### Étape 0 — Démarrage

- L’utilisateur ouvre Streamlit ou appelle l’API.
- `POST /sessions/start` crée un **`thread_id`** (identifiant de conversation mémorisé par LangGraph).

### Étape 1 — Saisie des symptômes

- Le patient saisit sa description.
- `POST /consultation/start` envoie `{ thread_id, symptoms }` au graphe.
- L’état initial contient : `question_count=0`, listes vides, `phase=collecting`.

### Étape 2 — Supervisor (première fois)

- Le **Supervisor** lit l’état et décide : « il faut collecter des infos » → `next = diagnostic_agent`.

### Étape 3 — DiagnosticAgent + boucle des 5 questions

Pour chaque question (1 à 5) :

1. **Enrichissement MCP** : analyse des symptômes (catégorie respiratoire, alerte, etc.).
2. **Génération de la question** via `generate_question()`.
3. **`interrupt()` LangGraph** : le graphe **s’arrête** et attend la réponse humaine (patient).
4. Le patient répond via Streamlit → `POST /consultation/resume` avec `patient_answer`.
5. L’API reprend avec `Command(resume=réponse)`.
6. L’outil **`ask_patient`** enregistre question + réponse et **incrémente `question_count`**.

Après 5 réponses :

7. **`build_diagnostic_summary()`** → `diagnostic_summary`.
8. **`recommend_interim_care()`** → `interim_care` (repos, hydratation, surveillance, consulter si aggravation).

### Étape 4 — Supervisor (après collecte)

- Détecte synthèse + recommandation → `next = physician_review`.

### Étape 5 — PhysicianReview (Human-in-the-Loop médecin)

1. **`interrupt()`** avec la synthèse et la recommandation intermédiaire.
2. Le médecin saisit traitement / instructions.
3. `POST /consultation/resume` avec `physician_treatment`.
4. `Command(resume=...)` → valeur stockée dans `physician_treatment`.

### Étape 6 — ReportAgent

- Agrège : symptômes, 5 Q/R, synthèse, recommandation, avis médecin.
- Produit `final_report` structuré + **disclaimer obligatoire**.

### Étape 7 — Fin

- Supervisor voit `final_report` → `next = FINISH` → fin du graphe.
- `GET /consultation/{thread_id}/report` retourne le rapport.

### Schéma séquentiel simplifié

```
START → Supervisor → DiagnosticAgent
                          ↓ (interrupt × 5 : questions patient)
         Supervisor ← DiagnosticAgent (×5)
         Supervisor → PhysicianReview
                          ↓ (interrupt : validation médecin)
         Supervisor ← PhysicianReview
         Supervisor → ReportAgent
         Supervisor → END
```

---

## 4. État partagé (`MedicalState`) — Ce que le prof peut demander

Fichier : `backend/app/state.py`

| Champ | Signification |
|-------|----------------|
| `messages` | Historique de messages LangChain (traçabilité) |
| `next` | Prochain nœud : `diagnostic_agent`, `physician_review`, `report_agent`, `FINISH` |
| `question_count` | Nombre de questions déjà répondues (0 à 5) |
| `interim_care` | Recommandation intermédiaire (texte) |
| `diagnostic_summary` | Synthèse clinique préliminaire |
| `physician_treatment` | Instructions du médecin (HITL) |
| `final_report` | Rapport final complet |
| `initial_symptoms` | Description initiale du patient |
| `patient_answers` | Liste des 5 réponses |
| `questions_asked` | Liste des 5 questions posées |
| `red_flags` | Signaux d’alerte détectés |
| `phase` | Étape métier : collecting, interim, physician, report, done |

**Pourquoi TypedDict ?**  
Pour typer l’état partagé entre tous les nœuds : contrat clair, lisible, conforme au cahier des charges.

**Pourquoi `GraphState` hérite de `MessagesState` ?**  
Compatibilité LangGraph / LangChain pour l’historique de messages.

---

## 5. Fichier par fichier — Rôle de chaque composant

### Racine du projet

| Fichier | Rôle |
|---------|------|
| `README.md` | Installation, lancement, commandes |
| `RAPPORT_PEDAGOGIQUE.md` | Ce document (soutenance) |
| `requirements.txt` | Dépendances Python |
| `langgraph.json` | Configuration **LangGraph Studio** (visualisation du graphe) |
| `docker-compose.yml` | Lancement backend + frontend en conteneurs |
| `Dockerfile` | Image Docker du projet |
| `.env.example` | Variables d’environnement (`API_URL`, etc.) |
| `pip.ini` | Timeouts pip (connexion lente) |

### `backend/app/` — Cœur applicatif

| Fichier | Rôle |
|---------|------|
| **`graph.py`** | Construit le **StateGraph** : ajoute les 4 nœuds, les arêtes, compile avec `MemorySaver` (persistance en mémoire par `thread_id`). Exporte `graph` pour l’API et LangGraph Studio. |
| **`state.py`** | Définit `MedicalState` et `GraphState` (état partagé). |
| **`api.py`** | **FastAPI** : endpoints REST, appelle `graph.invoke()` et `Command(resume=...)` pour reprendre après interruption. |
| **`models.py`** | Modèles **Pydantic** (bonus) pour JSON structuré (rapport, réponses). |

### `backend/app/nodes/` — Les 4 agents (nœuds du graphe)

| Fichier | Agent | Rôle |
|---------|-------|------|
| **`supervisor.py`** | Supervisor | **Chef d’orchestre** : lit l’état et choisit le prochain nœud via `next`. Fonction `route_supervisor()` pour les arêtes conditionnelles. |
| **`diagnostic_agent.py`** | DiagnosticAgent | Pose les questions (`interrupt`), appelle MCP, utilise `ask_patient`, génère synthèse + recommandation intermédiaire. |
| **`physician_review.py`** | PhysicianReview | **HITL médecin** : `interrupt()` affiche synthèse + recommandation, attend `physician_treatment`. |
| **`report_agent.py`** | ReportAgent | Assemble le **rapport final** en sections + disclaimer. |

### `backend/app/tools/` — Outils métier

| Fichier | Rôle |
|---------|------|
| **`patient_tools.py`** | **`ask_patient(question, answer, state)`** : enregistre Q/R, incrémente `question_count`. **`generate_question()`** : 5 questions types. **`detect_red_flags()`** : mots-clés d’alerte. |
| **`care_tools.py`** | **`recommend_interim_care()`** : recommandations sûres (repos, hydratation, surveillance). **`build_diagnostic_summary()`** : synthèse non diagnostique. |
| **`mcp_client.py`** | Client MCP : appelle `enrich_clinical_context` sur le serveur MCP ; **fallback local** si MCP indisponible. |

### `mcp_server/server.py` — Serveur MCP

| Élément | Détail |
|---------|--------|
| Framework | `FastMCP` |
| Outil exposé | `enrich_clinical_context(symptoms)` |
| Sortie JSON | `category` (respiratory, benign, urgent…), `hints`, `red_flag_check` |
| Intégration | Appelé depuis `DiagnosticAgent` via `enrich_symptoms_sync()` |

**Question prof typique** : *« Pourquoi MCP ? »*  
→ Pour découpler un service d’enrichissement réutilisable (protocole standard), comme en production multi-outils.

### `frontend/app.py` — Interface Streamlit

| Écran | Fonction |
|-------|----------|
| 1. Saisie patient | Formulaire symptômes → `POST /sessions/start` + `/consultation/start` |
| 2. Questions 1/5 → 5/5 | Affiche `pending_question`, envoie réponses via `/consultation/resume` |
| 3. Revue médecin | Affiche synthèse + recommandation, saisie médecin → resume |
| 4. Rapport final | `GET .../report` + disclaimer visible |

### `tests/`

| Fichier | Rôle |
|---------|------|
| **`test_workflow.py`** | 3 scénarios : respiratoire, red flags, cas bénin — vérifie 5 questions, interim, médecin, rapport. |
| **`test_api.py`** | Parcours complet via API FastAPI (TestClient). |

### `scripts/`

| Fichier | Rôle |
|---------|------|
| `fix_venv.ps1` | Recrée le venv si pip est cassé |
| `run_backend.ps1` / `run_frontend.ps1` | Lancement rapide sous Windows |

---

## 6. Les deux outils obligatoires (tools)

### `ask_patient`

- **Entrée** : `question`, `answer` (ou `None` si pas encore de réponse).
- **Sortie** : mise à jour de l’état (`questions_asked`, `patient_answers`, `question_count++`).
- **Où** : `patient_tools.py`, appelé depuis `diagnostic_agent.py`.

### `recommend_interim_care`

- **Entrée** : symptômes, réponses, éventuels red flags.
- **Sortie** : texte de recommandation intermédiaire (mesures générales + alerte si besoin).
- **Où** : `care_tools.py`, appelé après la 5ᵉ réponse.

---

## 7. Human-in-the-Loop (HITL) — Point clé pour le prof

**Définition** : le workflow s’**interrompt** pour attendre un humain avant de continuer.

**Implémentation** : `from langgraph.types import interrupt`

- **Patient** : dans `diagnostic_agent.py`, avant chaque question.
- **Médecin** : dans `physician_review.py`, avant le rapport final.

**Reprise** :

```python
from langgraph.types import Command
graph.invoke(Command(resume="réponse du patient ou du médecin"), config)
```

**Pourquoi pas un simple `input()` ?**  
Parce que l’API et Streamlit sont **décorrélés** du processus : le graphe peut reprendre plus tard avec le même `thread_id` (checkpoint `MemorySaver`).

---

## 8. API FastAPI — Endpoints à connaître

| Méthode | Route | Action |
|---------|-------|--------|
| POST | `/sessions/start` | Crée `thread_id` |
| POST | `/consultation/start` | Lance le graphe avec symptômes |
| POST | `/consultation/resume` | Reprend après interrupt (patient ou médecin) |
| GET | `/consultation/{thread_id}` | État courant (phase, question_count, interrupted…) |
| GET | `/consultation/{thread_id}/report` | Rapport final |
| GET | `/health` | Santé du service |
| GET | `/docs` | Swagger UI |

---

## 9. LangGraph Studio

- Fichier **`langgraph.json`** pointe vers `backend/app/graph.py:graph`.
- Commande : `langgraph dev`
- Permet de **visualiser** nœuds, transitions, interruptions et état — utile pour la démo au prof.

---

## 10. Tests — Ce qui est validé

| Scénario | Fichier | Vérifie |
|----------|---------|---------|
| Cas respiratoire | `test_workflow.py` | 5 questions, interim, rapport |
| Red flags | idem | Alerte / urgence dans recommandation |
| Cas bénin | idem | Parcours complet léger |
| API E2E | `test_api.py` | Chaîne HTTP complète |

Commande : `pytest tests/ -v` (avec `PYTHONPATH=.`).

---

## 11. Questions fréquentes du professeur — Réponses courtes

### « Est-ce un système de diagnostic ? »

**Non.** C’est une **orientation clinique préliminaire** pédagogique. Le rapport inclut un disclaimer. On n’utilise pas les termes « diagnostic » ou « prescription » comme produit final autonome.

### « Pourquoi LangGraph et pas un simple script ? »

LangGraph gère : **état partagé**, **routage conditionnel**, **interruptions HITL**, **checkpoints** par session. C’est adapté aux workflows multi-étapes avec humain dans la boucle.

### « Quel est le rôle du Supervisor ? »

Il centralise les **décisions de navigation** : quel agent appeler ensuite selon `question_count`, présence de synthèse, validation médecin, rapport final.

### « Pourquoi exactement 5 questions ? »

Contrainte du cahier des charges : collecte structurée et limitée, pour un projet académique maîtrisable et testable.

### « Comment fonctionne MCP dans votre projet ? »

Le serveur `mcp_server/server.py` expose `enrich_clinical_context`. Le client dans `mcp_client.py` l’appelle au début de chaque passage du DiagnosticAgent pour adapter les pistes (ex. voie respiratoire). Si MCP échoue, un **fallback local** assure la continuité.

### « Où est la persistance ? »

`MemorySaver` dans `graph.py` : état par `thread_id` en mémoire. Bonus possible : SQLite/PostgreSQL (non obligatoire dans la version de base).

### « Streamlit communique comment avec le backend ? »

Requêtes HTTP (`requests`) vers FastAPI ; pas d’appel direct au graphe depuis Streamlit → **séparation des couches** (bonne pratique).

### « Quelle est la différence entre synthèse et recommandation intermédiaire ? »

- **Synthèse** : récap des faits recueillis (symptômes + 5 Q/R), formulation prudente.  
- **Recommandation intermédiaire** : conseils généraux immédiats (repos, hydratation, quand consulter).

### « Que se passe-t-il en cas de red flags ? »

`detect_red_flags()` et MCP peuvent signaler une urgence ; `recommend_interim_care()` oriente vers une **évaluation médicale rapide** sans remplacer les urgences.

---

## 12. Vocabulaire à utiliser à l’oral

| Terme à utiliser | Terme à éviter |
|------------------|----------------|
| Orientation clinique préliminaire | Diagnostic médical |
| Recommandation intermédiaire | Prescription |
| Human-in-the-Loop | Remplacement du médecin |
| Agent / nœud LangGraph | « IA qui soigne » |

---

## 13. Démo rapide pour le prof (2 terminaux)

**Terminal 1 — Backend :**
```powershell
cd "Système multi-agents médical"
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH="."
uvicorn backend.app.api:app --reload --port 8000
```

**Terminal 2 — Frontend :**
```powershell
$env:API_URL="http://127.0.0.1:8000"
streamlit run frontend/app.py
```

**Alternative sans Streamlit :** http://127.0.0.1:8000/docs (Swagger).

---

## 14. Résumé en une phrase

> Un graphe LangGraph à quatre agents orchestre la collecte de cinq réponses patient, produit une orientation clinique préliminaire, attend la validation d’un médecin (HITL), puis génère un rapport final éthique — le tout exposé via FastAPI, Streamlit et enrichi par un outil MCP.

---

*Document généré pour la soutenance du projet « Système multi-agents médical avec LangGraph ».*
