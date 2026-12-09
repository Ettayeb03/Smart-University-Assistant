# 🎓 Smart University Assistant · EMSI

**L’assistant de l’École Marocaine des Sciences de l’Ingénieur (EMSI)** aide les étudiants et les candidats à retrouver une information sur les formations, le cursus, les campus ou la candidature. Il recherche des passages dans un corpus issu du [site officiel de l’EMSI](https://emsi.ma/) et affiche les liens des pages utilisées.

Exemples de questions à poser dans l’interface :

- Dans quelles villes se trouvent les campus de l’EMSI ?
- Quelles formations d’ingénieur propose l’école ?
- Comment déposer ma candidature ?

## Fonctionnalités

- **Assistant conversationnel.** Les conversations sont enregistrées par compte. Le panneau de gauche permet de reprendre un échange dont le titre est tiré du premier message.
- **Réponses documentées.** Le moteur de recherche sélectionne les passages pertinents. Si le corpus ne permet pas de répondre, l’assistant le signale.
- **Administration.** Les administrateurs disposent d’un tableau de bord, de la gestion des utilisateurs et d’une page d’import de fichiers PDF ou TXT jusqu’à **100 Mo par fichier**.
- **Connexion.** La session peut être restaurée après une actualisation tant que le jeton d’accès reste valide.

## Architecture et technologies

L’interface **Streamlit** communique avec l’API **FastAPI**. L’API utilise **SQLAlchemy** pour enregistrer les comptes, les conversations et les messages dans **PostgreSQL**.

Pour répondre à une question, le service RAG calcule sa représentation vectorielle avec **Sentence Transformers**, recherche les passages proches dans **ChromaDB**, puis transmet le contexte au modèle local **Qwen 2.5** via **Ollama**. Chaque passage conserve le titre et l’URL de sa page d’origine.

| Emplacement | Rôle |
| --- | --- |
| `frontend/app.py` et `frontend/assets/emsi_logo.png` | Interface et identité visuelle EMSI |
| `backend/api/routes.py` et `backend/core/` | Routes HTTP, configuration, connexion à la base et permissions |
| `backend/services/rag/` | Découpage des textes, embeddings, recherche et génération |
| `scripts/scrape_emsi.py` | Collecte des pages officielles |
| `data/emsi/emsi_rag_documents.jsonl` | Corpus avec un document par ligne |
| `scripts/index_emsi_rag.py` | Construction de l’index vectoriel à partir du corpus |
| `storage/rag/chroma/` et `storage/documents/` | Index local et documents importés |
| `docs/` | Rapport, cahier des charges et diagrammes UML |

## Installation sous Windows

Préparez **Git**, **Python 3.11**, **PostgreSQL** et **Ollama**. Tesseract est facultatif pour extraire le texte des PDF numérisés.

### 1. Installer les dépendances

```powershell
git clone https://github.com/Ettayeb03/Smart-University-Assistant.git
cd Smart-University-Assistant
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

### 2. Configurer PostgreSQL et Ollama

Dans `.env`, renseignez `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` et `DB_PASSWORD`. Définissez une valeur privée et aléatoire pour `JWT_SECRET_KEY`. Gardez ce fichier en local.

Créez la base indiquée par `DB_NAME` dans PostgreSQL, puis initialisez les tables. Démarrez Ollama et téléchargez le modèle utilisé par défaut.

```powershell
python init_db.py
ollama pull qwen2.5:3b
```

### 3. Indexer les données EMSI

Pour un premier lancement avec le corpus fourni, construisez l’index local. Le premier chargement du modèle d’embeddings nécessite une connexion Internet si le modèle est absent du cache.

```powershell
python scripts/index_emsi_rag.py
```

Pour **actualiser les sources**, lancez la collecte puis relancez l’indexeur après son succès. Le collecteur respecte les règles de `robots.txt`, espace ses requêtes et conserve le corpus précédent si la collecte est incomplète. Il couvre la présentation de l’école, les campus, les contacts, la candidature, le cursus et les formations.

```powershell
python scripts/scrape_emsi.py
if ($LASTEXITCODE -eq 0) { python scripts/index_emsi_rag.py }
```

## Lancement

Depuis la racine du projet, ouvrez deux terminaux PowerShell. Dans le premier, lancez l’API.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Dans le second, lancez l’interface.

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

Ouvrez [l’assistant EMSI](http://localhost:8501). L’API propose également un [contrôle de disponibilité](http://127.0.0.1:8000/health) et une [documentation interactive](http://127.0.0.1:8000/docs).

## Objectifs pédagogiques

Le projet met en pratique le développement d’une API REST, la gestion des accès par rôle et la persistance des conversations. Le pipeline RAG illustre comment relier une réponse générée localement aux documents qui la justifient.

## Auteur

**Ettayeb Benchekroune**
Étudiant en ingénierie informatique — Data Science & Intelligence Artificielle.
