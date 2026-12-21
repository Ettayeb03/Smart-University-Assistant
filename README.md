# 🎓 Smart University Assistant · EMSI

**L’assistant de l’École Marocaine des Sciences de l’Ingénieur (EMSI)** aide les étudiants et les candidats à retrouver une information sur les formations, le cursus, les campus ou la candidature. Il recherche des passages dans un corpus issu du [site officiel de l’EMSI](https://emsi.ma/) et affiche les liens des pages utilisées.

Exemples de questions à poser dans l’interface :

- Dans quelles villes se trouvent les campus de l’EMSI ?
- Quelles formations d’ingénieur propose l’école ?
- Comment déposer ma candidature ?

## Aperçu de l'application

Les captures ci-dessous proviennent de l'environnement local de démonstration. Les comptes et les indicateurs affichés ne constituent pas des statistiques réelles de l'EMSI.

| Connexion | Assistant | Administration |
| --- | --- | --- |
| ![Connexion](docs/screenshots/connexion.jpg) | ![Assistant conversationnel](docs/screenshots/assistant.jpg) | ![Tableau de bord](docs/screenshots/dashboard.jpg) |

## Contexte et objectifs

Le projet répond à un besoin d'accès rapide aux informations universitaires dispersées entre pages et documents. Il vise à centraliser la recherche, produire des réponses contextualisées, permettre la vérification des sources et proposer une administration des comptes et des documents.

## Fonctionnalités

- **Assistant conversationnel.** Les conversations sont enregistrées par compte. Le panneau de gauche permet de reprendre un échange dont le titre est tiré du premier message.
- **Réponses documentées.** Le moteur de recherche sélectionne les passages pertinents. Si le corpus ne permet pas de répondre, l’assistant le signale.
- **Administration.** Les administrateurs disposent d’un tableau de bord, de la gestion des utilisateurs et d’une page d’import de fichiers PDF ou TXT jusqu’à **100 Mo par fichier**.
- **Connexion.** La session peut être restaurée après une actualisation tant que le jeton d’accès reste valide.

## Architecture et technologies

L’interface **Streamlit** communique avec l’API **FastAPI**. L’API utilise **SQLAlchemy** pour enregistrer les comptes, les conversations et les messages dans **PostgreSQL**.

Pour répondre à une question, le service RAG calcule sa représentation vectorielle avec **Sentence Transformers**, recherche les passages proches dans **ChromaDB**, puis transmet le contexte au modèle local **Qwen 2.5** via **Ollama**. Chaque passage conserve le titre et l’URL de sa page d’origine.

### Architecture globale

```mermaid
flowchart LR
    U["Utilisateur"] --> F["Streamlit"]
    F --> A["FastAPI"]
    A --> P["PostgreSQL"]
    A --> R["Service RAG"]
    R --> E["Sentence Transformers"]
    R --> C["ChromaDB"]
    R --> O["Ollama · Qwen 2.5 3B"]
    O --> R
    R --> A
```

### Pipeline RAG

```mermaid
flowchart LR
    S["Sources EMSI"] --> X["Extraction et découpage"]
    X --> I["Embeddings"]
    I --> V["Index ChromaDB"]
    Q["Question"] --> QE["Vectorisation"]
    QE --> V
    V --> T["Passages filtrés"]
    T --> L["LLM local"]
    L --> R["Réponse et sources"]
```

La recherche utilise la distance cosinus et écarte les passages dont la distance dépasse le seuil configurable (`RAG_MAX_COSINE_DISTANCE`, 0,72 par défaut dans le code consulté). L'API transmet jusqu'à six messages précédents au service RAG, qui sélectionne jusqu'à quatre messages récents pour son contexte. L'importation et l'extraction des documents sont distinctes de leur indexation vectorielle.

Le RAG peut réduire le risque d'hallucinations, sans garantir l'exactitude de toutes les réponses.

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

## Tests et validation

La grille de tests proposée est disponible dans [docs/VALIDATION.md](docs/VALIDATION.md). Elle couvre l'authentification, les droits, la recherche sémantique, les relances, les sources et l'import documentaire. Les résultats quantitatifs ne sont pas encore mesurés sur un jeu de référence.

## Organisation GitHub

Pour une nouvelle fonctionnalité, créer une branche, sélectionner les fichiers concernés, effectuer un commit explicite, puis ouvrir une Pull Request.

```bash
git switch -c feature/amélioration-rag
git add chemin/du/fichier
git commit -m "feat: improve RAG pipeline"
git push -u origin feature/amélioration-rag
```

Exemple de workflow à appliquer aux contributions réelles ; il ne constitue pas un historique de contributions.

## Perspectives

- Automatiser l'actualisation du corpus officiel.
- Évaluer l'exactitude, la pertinence des sources et les réponses hors corpus.
- Mesurer et optimiser la latence.
- Étudier le déploiement et l'assistance multilingue.

## Auteur

**Ettayeb Benchekroune**
Étudiant en ingénierie informatique — Data Science & Intelligence Artificielle.
## Vérifications automatiques (CI/CT)

Le projet utilise GitHub Actions. Détails complets dans [`docs/CI_CT.md`](docs/CI_CT.md).

| Workflow | Déclencheur | Rôle |
|---|---|---|
| `ci.yml` | chaque push / pull request | Ruff (qualité), Bandit (sécurité), Pytest (unitaires + intégration) sur Python 3.11 et 3.12, couverture ≥ 85 % |
| `ct.yml` | chaque lundi, manuel, ou changement du corpus / du RAG | évalue la recherche documentaire (hit-rate, MRR), actualise le corpus EMSI et ne le commite que s'il passe le garde-fou |

Lancer les mêmes contrôles en local :

```bash
python -m pip install -r requirements-ci.txt          # outils + dépendances légères (sans PyTorch)
ruff check backend scripts tests
bandit -r backend scripts -ll
python -m pytest                                       # couverture et seuil configurés dans pyproject.toml
python scripts/evaluate_retrieval.py --report-dir reports/ct
```

Les tests n'ont besoin ni de PostgreSQL (SQLite en mémoire), ni d'Ollama, ni de ChromaDB (composants simulés).
Les identifiants utilisés par la CI sont factices.

## Tests de performance Apache JMeter

Consulter [la documentation JMeter](tests/performance/README.md).
