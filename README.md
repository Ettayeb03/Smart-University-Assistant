# EMSI Assistant

Assistant conversationnel consacré à l’École Marocaine des Sciences de l’Ingénieur (EMSI). Le projet comprend une interface Streamlit, une API FastAPI, PostgreSQL pour les comptes et conversations, ChromaDB pour les passages documentaires, des embeddings multilingues Sentence Transformers et Ollama pour la génération locale.

## Se repérer dans le projet

| Emplacement | Contenu |
| --- | --- |
| `frontend/` | Interface Streamlit, historique des conversations, logo et composant de session. |
| `backend/` | API FastAPI. Les routes sont dans `api/`, les modèles SQLAlchemy dans `models/`, les schémas de requêtes et de réponses dans `schemas/` et la recherche documentaire dans `services/rag/`. |
| `scripts/` et `data/emsi/` | Collecte des pages EMSI, corpus JSONL et script d’indexation. |
| `storage/documents/` et `storage/rag/chroma/` | Documents importés et index vectoriel local. |
| `models/tessdata/` | Ressources de reconnaissance de texte pour les documents numérisés. |
| `docs/` | Cahier des charges, rapport et diagrammes dans `docs/uml/`. |
| `archive/` et `data/archive/` | Anciens scripts, corpus historiques et sauvegardes du code dans `archive/snapshots/`. |

`init_db.py` initialise les tables PostgreSQL. Les fichiers `fix_test_users.py` et `fix_test_users.sql` concernent la maintenance des comptes de test.

## Prérequis

- Python 3.11 ou plus récent
- PostgreSQL accessible selon les paramètres du fichier `.env`
- Ollama avec le modèle `qwen2.5:3b` (`ollama pull qwen2.5:3b`)
- Tesseract OCR pour l’import de PDF numérisés (optionnel, langue française/anglaise/arabe)

## Installation

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Renseignez localement les paramètres PostgreSQL et remplacez `JWT_SECRET_KEY` et `DB_PASSWORD` par des valeurs privées. Ne commitez pas `.env`.

Créez la base PostgreSQL indiquée dans `DB_NAME`, puis initialisez les tables :

```powershell
python init_db.py
```

## Collecter et indexer les pages EMSI

Le scraper consulte `https://emsi.ma/robots.txt` avant toute page. Il ne suit que les URL HTTPS de `emsi.ma`, attend entre les requêtes, exige les catégories présentation, campus, contact, candidature, cursus et formations, puis écrit un JSONL atomiquement. Une collecte incomplète ou une erreur réseau conserve le corpus précédent.

```powershell
python scripts/scrape_emsi.py
python scripts/index_emsi_rag.py
```

Les documents sont enregistrés dans `data/emsi/emsi_rag_documents.jsonl`. Chaque ligne comprend `text`, `title`, `url`, `collected_at`, `document_id` et `category`. L’indexeur les découpe, calcule les embeddings et utilise la collection Chroma `emsi_documents` configurée par `VECTOR_COLLECTION`. Il ne touche pas aux anciennes collections.

Le modèle d’embeddings multilingue est téléchargé au premier démarrage si absent du cache local. L’indexeur ne peut fonctionner qu’après la collecte et le chargement du modèle.

## Démarrer l’application

Dans deux terminaux, avec l’environnement virtuel activé :

```powershell
python -m uvicorn backend.main:app --reload
```

```powershell
python -m streamlit run frontend/app.py
```

L’API est disponible sur `http://127.0.0.1:8000` et sa documentation interactive sur `/docs`. Streamlit utilise `API_URL` (par défaut `http://127.0.0.1:8000`).

La page Documents accepte les fichiers PDF et TXT jusqu’à **100 Mo par fichier**. Après connexion, l’application conserve la session dans un cookie limité à la durée du jeton d’accès (30 minutes par défaut). À l’actualisation, elle restaure la session et recharge l’historique des conversations depuis l’API. Dans la page Assistant, l’historique apparaît dans un panneau latéral gauche de style messagerie. Les titres sont générés à partir du premier message. La barre supérieure affiche le nom et le rôle du compte connecté. Après expiration du jeton, une nouvelle connexion est nécessaire.

## Réponses et sources

Le chatbot ne répond qu’à partir des passages EMSI retrouvés dans la collection. Un seuil de distance cosinus et un filtre par thème (campus, admissions, cursus, formations ou frais) écartent les résultats faibles ou hors sujet. Si aucun passage ne convient, l’assistant indique qu’il ne trouve pas l’information. Les réponses retenues affichent le titre et l’URL officielle de chaque source récupérée.

## Références historiques

L’ancien corpus UCA et ses indexeurs sont conservés sous `data/archive/uca/` et `archive/uca/scripts/` à titre d’historique. Ils ne sont plus référencés par le code actif et ne sont pas utilisés par la collection EMSI.

## Vérifications

```powershell
python -m compileall -q backend frontend scripts
```

Le dépôt ne contient actuellement aucune suite de tests automatisés. Une collecte réelle exige un accès réseau vers `emsi.ma`; l’indexation exige ensuite les dépendances RAG et le cache du modèle d’embeddings.

Les captures de l’ancienne interface du rapport ont été remplacées par des emplacements neutres. Actualisez-les après avoir lancé l’application EMSI et obtenu de nouvelles captures.
