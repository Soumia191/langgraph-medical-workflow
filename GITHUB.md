# Publier le projet sur GitHub

## 1. Créer le dépôt sur GitHub

1. Allez sur https://github.com/new  
2. Nom du dépôt : `systeme-multi-agents-medical-langgraph` (ou autre)  
3. **Ne cochez pas** « Add a README » (déjà présent localement)  
4. Créez le dépôt vide  

## 2. Premier push (depuis votre PC)

```powershell
cd "C:\Users\SOUMIA\Desktop\Système multi-agents médical"

# Si pas encore fait
git init
git add .
git status

git commit -m "Initial commit: système multi-agents médical LangGraph"

git branch -M main
git remote add origin https://github.com/VOTRE_USERNAME/VOTRE_REPO.git
git push -u origin main
```

Remplacez `VOTRE_USERNAME` et `VOTRE_REPO` par vos valeurs.

## 3. Authentification GitHub

- **HTTPS** : token personnel (Settings → Developer settings → Personal access tokens)  
- **SSH** : `git remote add origin git@github.com:VOTRE_USERNAME/VOTRE_REPO.git`

## 4. Fichiers exclus du dépôt (.gitignore)

- `.venv/` — environnement Python local  
- `.env` — secrets (gardez `.env.example`)  
- `__pycache__/`, `.pytest_cache/`  

## 5. Vérifications avant push

- [ ] Aucun fichier `.env` avec clés API  
- [ ] Captures dans `screens/` si vous les utilisez dans `RAPPORT.md`  
- [ ] `README.md` et `RAPPORT.md` à jour  

## 6. Commandes utiles ensuite

```powershell
git add .
git commit -m "Description des changements"
git push
```
