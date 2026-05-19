# Guide des captures d’écran — Rapport professeur

Faites ces captures **pendant une démo complète** (backend + Streamlit lancés).

**Avant de commencer :**
```powershell
# Terminal 1
$env:PYTHONPATH="."
uvicorn backend.app.api:app --reload --port 8000

# Terminal 2
$env:PYTHONPATH="."
$env:API_URL="http://127.0.0.1:8000"
streamlit run frontend/app.py
```

Enregistrez les images dans : `docs/screenshots/`  
Nommez-les exactement comme ci-dessous (pour le rapport `RAPPORT.md`).

---

## Captures obligatoires (8)

### 1 — `fig01-accueil.png`
**Où :** http://localhost:8501 — écran d’accueil OrientClinic  
**Quand :** avant de cliquer sur « Lancer le parcours »  
**Montrer :**
- Bannière OrientClinic + stepper (étape 1 active)
- Zone de saisie des symptômes
- Exemples (Respiratoire / Signaux d’alerte / Bénin)
- Carte éthique à droite (« ne remplace pas une consultation »)

---

### 2 — `fig02-question-1.png`
**Où :** phase **Entretien** — 1ʳᵉ question  
**Quand :** juste après le démarrage du parcours  
**Montrer :**
- Stepper sur « 2. Entretien »
- Pastilles 1–5 (seule la 1 active)
- Barre de progression « 0/5 » ou « 1/5 »
- Texte de la question dans la carte
- Panneau agents : **DiagnosticAgent** mis en avant

---

### 3 — `fig03-question-3.png`
**Où :** milieu de l’entretien (question 3 ou 4)  
**Quand :** après 2–3 réponses envoyées  
**Montrer :**
- Progression « 2/5 » ou « 3/5 »
- **Fil de l’entretien** (expanders Q/R) dans la colonne de droite
- Une nouvelle question affichée

---

### 4 — `fig04-synthese-interim.png`
**Où :** phase **Validation médecin**  
**Quand :** après la 5ᵉ réponse (avant de saisir le médecin)  
**Montrer :**
- Stepper « 3. Validation »
- Colonne gauche : **Synthèse clinique préliminaire**
- Colonne droite : **Recommandation intermédiaire**
- Zone « Espace médecin — Human-in-the-Loop »

---

### 5 — `fig05-rapport-final.png`
**Où :** phase **Rapport**  
**Quand :** après validation médecin  
**Montrer :**
- Message de succès
- Bouton **Télécharger le rapport**
- Extrait du rapport structuré
- **Disclaimer rouge** en bas

---

### 6 — `fig06-api-swagger.png`
**Où :** http://127.0.0.1:8000/docs  
**Montrer :**
- Liste des endpoints : `/sessions/start`, `/consultation/start`, `/consultation/resume`, etc.
- (Optionnel) un endpoint déplié, ex. `POST /consultation/resume`

---

### 7 — `fig07-langgraph-studio.png` *(si vous utilisez LangGraph Studio)*
**Où :** interface LangGraph Studio (`langgraph dev`)  
**Montrer :**
- Graphe avec les 4 nœuds : supervisor, diagnostic_agent, physician_review, report_agent
- Flèches entre les nœuds

**Si vous n’avez pas Studio :** faites une capture du fichier `backend/app/graph.py` ouvert dans l’éditeur → nommez `fig07-graphe-code.png`

---

### 8 — `fig08-tests-pytest.png`
**Où :** terminal après :
```powershell
$env:PYTHONPATH="."
pytest tests/ -v
```
**Montrer :**
- Les 4 tests **PASSED** (workflow + API)

---

## Captures bonus (recommandées)

| Fichier | Contenu |
|---------|---------|
| `fig09-sidebar-agents.png` | Sidebar « À propos » + agents LangGraph |
| `fig10-exemple-red-flags.png` | Accueil avec cas « Signaux d’alerte » chargé |
| `fig11-terminal-backend.png` | Terminal uvicorn avec lignes `POST /consultation/resume` 200 OK |

---

## Comment faire la capture (Windows)

1. `Win + Shift + S` → sélectionner la zone  
2. Coller dans Paint → Enregistrer sous → `docs/screenshots/figXX-....png`

---

## Dans le rapport (`RAPPORT.md`)

Pour chaque image :

```markdown
### Figure 3 — Entretien patient (question 3/5)

![Entretien OrientClinic](docs/screenshots/fig03-question-3.png)

*Capture : phase Entretien, fil Q/R visible, DiagnosticAgent actif.*
```

---

## Checklist avant envoi au prof

- [ ] 8 captures obligatoires présentes
- [ ] Texte lisible (pas flou)
- [ ] Disclaimer visible sur fig05
- [ ] Swagger montre bien `/consultation/resume`
- [ ] Tests en vert (fig08)
