# Rapport — Système multi-agents médical avec LangGraph

**Projet académique**  
**Auteur :** [Votre nom]  
**Encadrant :** [Nom du professeur]  
**Date :** [Mois / Année]

---

## 1. Introduction

### 1.1 Objectif du projet

Ce projet vise à concevoir et implémenter un **système multi-agents** basé sur **LangGraph**, capable de simuler un **parcours d’orientation clinique préliminaire**. Le système accompagne un scénario pédagogique en quatre temps :

1. Collecte de la description initiale du patient ;
2. Pose de **cinq questions** structurées ;
3. Production d’une **synthèse clinique préliminaire** et d’une **recommandation intermédiaire** ;
4. **Validation par un médecin** (Human-in-the-Loop) ;
5. Génération d’un **rapport final** structuré.

Il s’agit d’un **outil d’aide à l’orientation**, développé dans un cadre universitaire, et **non d’un dispositif de diagnostic médical automatisé**.

### 1.2 Contrainte éthique

Le vocabulaire et les sorties du système respectent les termes suivants :

- **Orientation clinique préliminaire** (et non « diagnostic ») ;
- **Recommandation intermédiaire** (et non « prescription »).

Chaque rapport final inclut l’avertissement obligatoire :

> **Ce système ne remplace pas une consultation médicale.**

---

## 2. Architecture globale

Le projet est organisé en **quatre couches** distinctes :

| Couche | Technologie | Rôle |
|--------|-------------|------|
| **Frontend** | Streamlit (OrientClinic) | Interface utilisateur : saisie, Q/R, validation médecin, rapport |
| **API** | FastAPI | Exposition REST, gestion des sessions, reprise après interruption |
| **Orchestration** | LangGraph + LangChain | Workflow multi-agents, état partagé, checkpoints |
| **Services** | MCP (Model Context Protocol) | Enrichissement du contexte clinique à partir des symptômes |

### Flux de données

```
Utilisateur (Streamlit)
        │  HTTP (JSON)
        ▼
   FastAPI (api.py)
        │  invoke / Command(resume)
        ▼
   Graphe LangGraph (graph.py)
        │
        ├──► Outils métier (patient_tools, care_tools)
        └──► Client MCP (mcp_client.py) ──► Serveur MCP
```

Cette séparation garantit la **modularité** : l’interface ne communique jamais directement avec LangGraph, mais uniquement via l’API.

---

## 3. Architecture multi-agents

Le workflow repose sur **quatre nœuds** (agents) coordonnés par un **Supervisor**.

### 3.1 Supervisor

- **Fichier :** `backend/app/nodes/supervisor.py`
- **Rôle :** Chef d’orchestre. Lit l’état partagé et décide du prochain nœud à activer (`diagnostic_agent`, `physician_review`, `report_agent` ou fin du graphe).
- **Intérêt :** Centraliser la logique de navigation et respecter le scénario imposé par le cahier des charges.

### 3.2 DiagnosticAgent

- **Fichier :** `backend/app/nodes/diagnostic_agent.py`
- **Rôle :**
  - Appeler le **client MCP** pour enrichir le contexte ;
  - Poser **exactement cinq questions** via l’outil `ask_patient` ;
  - Interrompre le graphe (`interrupt`) pour attendre chaque réponse patient ;
  - Générer la **synthèse clinique préliminaire** et la **recommandation intermédiaire** via `recommend_interim_care`.

### 3.3 PhysicianReview

- **Fichier :** `backend/app/nodes/physician_review.py`
- **Rôle :** Point **Human-in-the-Loop** côté médecin. Le graphe s’interrompt pour afficher la synthèse et la recommandation intermédiaire, puis attend les instructions du professionnel (`physician_treatment`).

### 3.4 ReportAgent

- **Fichier :** `backend/app/nodes/report_agent.py`
- **Rôle :** Assembler le **rapport final** (motif, questionnaire, synthèse, recommandation, intervention médecin) et insérer le **disclaimer** obligatoire.

---

## 4. Workflow du système

Le parcours suit l’enchaînement strict suivant :

```
START
  → Supervisor
  → DiagnosticAgent
       → [interrupt] Question 1 → réponse patient
       → … (× 5)
       → Synthèse + recommandation intermédiaire
  → Supervisor
  → PhysicianReview
       → [interrupt] Validation médecin
  → Supervisor
  → ReportAgent
  → Supervisor
  → END
```

### Détail des étapes

1. **Création de session** : l’API génère un `thread_id` (identifiant de conversation).
2. **Démarrage** : envoi des symptômes initiaux ; le Supervisor oriente vers le DiagnosticAgent.
3. **Collecte (×5)** : pour chaque question, le graphe s’interrompt ; l’utilisateur répond via l’interface ; reprise avec `Command(resume=réponse)`.
4. **Synthèse** : après la cinquième réponse, génération de `diagnostic_summary` et `interim_care`.
5. **Revue médecin** : nouvelle interruption ; saisie de `physician_treatment`.
6. **Rapport** : le ReportAgent produit `final_report` ; fin du workflow.

---

## 5. État partagé (MedicalState)

**Fichier :** `backend/app/state.py`

L’état est défini par un `TypedDict` (`MedicalState`) étendu en `GraphState` (compatibilité messages LangChain).

| Champ | Description |
|-------|-------------|
| `messages` | Historique des messages (traçabilité LangChain) |
| `next` | Prochain nœud : `diagnostic_agent`, `physician_review`, `report_agent`, `FINISH` |
| `question_count` | Nombre de questions déjà répondues (0 à 5) |
| `initial_symptoms` | Description initiale du cas |
| `questions_asked` / `patient_answers` | Listes des 5 questions et réponses |
| `diagnostic_summary` | Synthèse clinique préliminaire |
| `interim_care` | Recommandation intermédiaire |
| `physician_treatment` | Instructions du médecin (HITL) |
| `final_report` | Rapport final structuré |
| `red_flags` | Signaux d’alerte détectés dans le texte |
| `phase` | Étape métier : collecting, interim, physician, report, done |

Tous les agents **lisent et mettent à jour** cet état ; c’est le mécanisme de **mémoire collective** du système multi-agents.

---

## 6. Outils (Tools)

### 6.1 `ask_patient`

- **Fichier :** `backend/app/tools/patient_tools.py`
- **Entrée :** une question, une réponse (optionnelle lors de la pose).
- **Sortie :** mise à jour de `question_count`, `questions_asked`, `patient_answers`.
- **Comportement :** incrémente le compteur uniquement lorsqu’une réponse est enregistrée ; garantit **exactement cinq** échanges.

### 6.2 `recommend_interim_care`

- **Fichier :** `backend/app/tools/care_tools.py`
- **Entrée :** symptômes, réponses, éventuels red flags.
- **Sortie :** texte de **recommandation intermédiaire** (repos, hydratation, surveillance, consulter en cas d’aggravation).
- **Cas particulier :** si des signaux d’alerte sont détectés, orientation vers une **évaluation médicale rapide** (sans se substituer aux urgences).

Fonction associée : `build_diagnostic_summary()` pour la synthèse clinique préliminaire.

### 6.3 Intégration MCP

- **Serveur :** `mcp_server/server.py` — outil `enrich_clinical_context`
- **Client :** `backend/app/tools/mcp_client.py` — appelé par le DiagnosticAgent, avec repli local si le serveur MCP est indisponible.

---

## 7. Human-in-the-Loop

Le **Human-in-the-Loop (HITL)** permet d’intégrer un humain dans une boucle automatisée sans perdre l’état du workflow.

### Mécanisme technique

- Utilisation de `interrupt()` (LangGraph) dans les nœuds DiagnosticAgent et PhysicianReview.
- Le graphe **suspend** son exécution et expose une valeur d’attente (question patient ou revue médecin).
- Reprise via l’API : `graph.invoke(Command(resume=valeur), config)`.

### Deux niveaux HITL

| Niveau | Acteur | Moment |
|--------|--------|--------|
| Patient | Utilisateur de l’interface | Après chaque question (×5) |
| Médecin | Professionnel simulé | Avant génération du rapport final |

Cette approche illustre un cas réaliste : l’IA propose une orientation, le **médecin valide ou complète** avant le document final.

---

## 8. API FastAPI

**Fichier :** `backend/app/api.py`

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/health` | Vérification du service |
| GET | `/` | Liste des routes disponibles |
| POST | `/sessions/start` | Création d’un `thread_id` |
| POST | `/consultation/start` | Démarrage avec symptômes |
| POST | `/consultation/resume` | Reprise après interrupt (patient ou médecin) |
| GET | `/consultation/{thread_id}` | État courant de la consultation |
| GET | `/consultation/{thread_id}/report` | Rapport final |

La persistance d’état repose sur **MemorySaver** (checkpoint LangGraph) associé au `thread_id`.

**Documentation interactive :** http://127.0.0.1:8000/docs

---

## 9. Interface utilisateur (Streamlit)

L’interface **OrientClinic** (`frontend/app.py`, thème `frontend/theme.py`) communique exclusivement avec l’API FastAPI. Elle propose un parcours en quatre écrans avec stepper horizontal, panneau des agents LangGraph et fil d’entretien Q/R.

### 9.1 Saisie du patient

![Saisie patient](./screens/saisie_patient.png)

**Description :** Écran d’accueil du parcours. L’utilisateur décrit ses symptômes ou charge un **cas démo** (respiratoire, signaux d’alerte, épisode bénin). Le bouton « Lancer le parcours OrientClinic » crée une session API et démarre le graphe LangGraph. La carte éthique rappelle que le système ne remplace pas une consultation médicale.

---

### 9.2 Questions / Réponses

![Questions](./screens/questions.png)

**Description :** Phase **Entretien**. Le DiagnosticAgent pose **cinq questions** une par une. L’interface affiche la progression (barre et pastilles 1 à 5), la question courante et le fil des échanges précédents. Chaque réponse est envoyée à `POST /consultation/resume` avec `patient_answer`, ce qui relance le graphe via `Command(resume=…)`.

---

### 9.3 Revue médecin

![Revue médecin](./screens/revue_medecin.png)

**Description :** Phase **Validation** (Human-in-the-Loop médecin). Après la cinquième réponse, l’écran présente la **synthèse clinique préliminaire** et la **recommandation intermédiaire** côte à côte. Le médecin saisit traitement ou instructions ; la validation déclenche la reprise du graphe et l’activation du ReportAgent.

---

### 9.4 Rapport final

![Rapport final](./screens/rapport_final.png)

**Description :** Phase **Rapport**. Affichage du document structuré (motif, questionnaire, synthèse, recommandation, intervention médecin). Un bouton permet de **télécharger** le rapport en `.txt`. Le **disclaimer** obligatoire est visible en bas de page.

---

## 10. Tests réalisés

**Fichiers :** `tests/test_workflow.py`, `tests/test_api.py`

**Commande :**

```bash
PYTHONPATH=. pytest tests/ -v
```

### Scénario 1 — Cas respiratoire simple

- **Symptômes :** toux sèche, mal de gorge, fièvre légère.
- **Vérifications :** 5 questions, `interim_care` présent, validation médecin, `final_report` avec disclaimer.

### Scénario 2 — Signaux d’alerte (red flags)

- **Symptômes :** douleur thoracique, difficulté respiratoire.
- **Vérifications :** détection d’alerte, recommandation orientant vers une prise en charge rapide, parcours complet jusqu’au rapport.

### Scénario 3 — Cas bénin

- **Symptômes :** fatigue légère sans signe associé grave.
- **Vérifications :** parcours standard, recommandations de surveillance à domicile, rapport généré.

Un test d’**intégration API** (`test_api_full_flow`) valide la chaîne HTTP complète (session → start → resume × N → rapport).

---

## 11. Conclusion

### 11.1 Apports du projet

- Maîtrise d’un **workflow LangGraph** avec routage conditionnel et interruptions.
- Mise en œuvre d’une architecture **multi-agents** lisible (Supervisor + agents spécialisés).
- Intégration **API / frontend / MCP** dans un projet structuré et testable.
- Prise en compte des **contraintes éthiques** dès la conception (vocabulaire, disclaimer).

### 11.2 Limites

- **Pas de diagnostic médical réel** : règles et modèles de questions prédéfinis, sans validation clinique.
- **Persistance en mémoire** : redémarrage du serveur = perte des sessions (sauf reprise manuelle).
- **MCP optionnel** : repli local si le serveur MCP n’est pas démarré.
- **Pas de déploiement réglementaire** : projet pédagogique uniquement.

### 11.3 Perspectives

- Persistance SQLite / PostgreSQL pour les consultations.
- Export PDF du rapport.
- Connexion à un LLM pour personnaliser les questions (toujours sous supervision humaine).
- Déploiement Docker en environnement de démonstration.

---

## 12. Disclaimer

Ce projet est réalisé à des **fins académiques**. Les sorties produites constituent une **orientation clinique préliminaire** et une **recommandation intermédiaire** à titre illustratif.

> **Ce système ne remplace pas une consultation médicale.**  
> Toute personne présentant des symptômes inquiétants ou des signaux d’alerte doit consulter un professionnel de santé ou les services d’urgence compétents.

---

## Annexes

### Structure du dépôt

```
backend/app/          # Graphe, API, nœuds, outils
frontend/             # Interface OrientClinic (Streamlit)
mcp_server/           # Serveur MCP
tests/                # Tests automatisés
screens/              # Captures d’écran du rapport
langgraph.json        # Configuration LangGraph Studio
```

### Technologies utilisées

Python 3.11 · LangGraph · LangChain · FastAPI · Streamlit · MCP · pytest

---

*Fin du rapport — Système multi-agents médical avec LangGraph*
