# CI / CT — Smart University Assistant

Responsable : **Asmae** · branche `feature/ci-ct`

## 1. Objectif

Garantir automatiquement, à chaque modification, que le code est propre, sûr et testé (**CI**), et que
l'assistant retrouve toujours la bonne information dans la base de connaissances EMSI (**CT**).

## 2. Vue d'ensemble

```
push / pull request ──► CI : lint ─┐
                                   ├─► tests + couverture ≥ 85 % ─► rapports (artefacts)
                         sécurité ─┘

lundi / manuel / corpus modifié ──► CT : évaluation du corpus ──► (si refresh) collecte ──► garde-fou ──► commit
```

## 3. Workflows

### `.github/workflows/ci.yml`
| Job | Outil | Échoue si |
|---|---|---|
| `lint` | Ruff | erreur de syntaxe, import inutile, nom indéfini, bug probable (règles E4/E7/E9/F/B/W) |
| `security` | Bandit `-ll` | alerte de sévérité moyenne ou haute dans `backend/` ou `scripts/` |
| `tests` | Pytest + pytest-cov (3.11 et 3.12) | un test échoue ou couverture < 85 % |

Artefacts : `bandit-report`, `test-reports-py3.x` (JUnit XML, `coverage.xml`, rapport HTML `htmlcov/`).
Un résumé de couverture est affiché dans l'onglet *Summary* du run.

La CI installe `requirements-ci.txt` (sans PyTorch ni ChromaDB, ~2 Go économisés) : le RAG est testé avec de
faux composants, la base avec SQLite en mémoire.

### `.github/workflows/ct.yml`
| Job | Quand | Action |
|---|---|---|
| `evaluate` | push/PR touchant corpus, RAG, évaluation ; chaque lundi ; manuel | valide le corpus JSONL, mesure hit-rate@5 et MRR avec BM25, appelle `mlops/evaluate.py` s'il existe |
| `refresh-data` | lundi ou manuel (`refresh_data=true`) | collecte emsi.ma (robots.txt respecté), compare le **contenu**, évalue le nouveau corpus, commite seulement s'il est meilleur ou égal au seuil |

Le garde-fou (`--min-hit-rate`, défaut 0.8) empêche qu'un site modifié ou une collecte partielle dégrade l'assistant.
Le corpus n'est pas commité si seule la date de collecte a changé.

## 4. Tests (124)

| Dossier | Contenu |
|---|---|
| `tests/unit/` | sécurité (hash, JWT : expiré, falsifié, `alg=none`), schémas Pydantic, découpage RAG, `RAGService.answer` simulé, extraction PDF/TXT, scraper (redirections, robots.txt, domaine), évaluation, vector store |
| `tests/integration/` | API complète avec SQLite en mémoire : inscription/connexion, rôles (étudiant ≠ admin), CRUD utilisateurs avec suppression logique, upload/traitement de documents (traversée de chemin, fichiers invalides), chat et conversations (isolation entre utilisateurs, erreurs 422/500) |

## 5. Évaluation CT

Jeu de test : `evaluation/retrieval_eval.json` (12 questions, catégorie attendue + mot-clé attendu).
Un cas réussit si un des 5 meilleurs passages est de la bonne catégorie et contient le fait attendu.

Dernier résultat sur le corpus versionné : **hit-rate@5 = 92 % (11/12), MRR = 0,81**.
Échec connu : « Comment candidater à l'EMSI ? » — la page *candidature* est surtout un formulaire (liste de pays),
presque sans texte utile. Piste : ajouter une page FAQ/procédure d'admission au corpus.

## 6. Commandes locales

```bash
python -m pip install -r requirements-ci.txt
ruff check backend scripts tests
bandit -r backend scripts -ll
python -m pytest
python scripts/evaluate_retrieval.py --report-dir reports/ct
```

## 7. Prérequis GitHub

- Les workflows planifiés (`schedule`) ne tournent que depuis la **branche par défaut** : fusionner `feature/ci-ct` dans `main`.
- `refresh-data` pousse sur la branche courante : si `main` est protégée, autoriser `github-actions[bot]` ou remplacer le `git push` par une pull request.
- Ajouter un *status check* obligatoire (`lint`, `security`, `tests`) dans *Settings → Branches* pour bloquer les merges rouges.

## 8. Limites assumées

- L'évaluation CT est lexicale (BM25), déterministe et rapide ; elle ne mesure pas la qualité des réponses du LLM (rôle de l'évaluation MLflow de l'équipe MLOps, branchée via `mlops/evaluate.py`).
- La CI ne teste ni Ollama, ni PostgreSQL réels ; la CD (Ilyass) et JMeter (Tayeb) couvrent le déploiement et la charge.
- Un index unique partiel PostgreSQL (e-mail actif) n'existe pas sous SQLite : ce comportement n'est pas couvert par les tests d'intégration.
