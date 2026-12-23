# Smart University Assistant - Evaluation RAGAS

## Responsable

Taha El bal - MLOps et evaluation du systeme RAG.

## Objectif

Evaluer automatiquement la qualite des reponses du chatbot
Smart University Assistant avec le framework RAGAS.

RAGAS devient le framework principal d'evaluation.
MLflow est temporairement conserve pour la compatibilite
avec les configurations Docker et CD existantes.

## Architecture

- Generation : Qwen 2.5 3B via Ollama.
- Evaluation : Qwen 2.5 7B via Ollama.
- Vector database : ChromaDB.
- Embeddings : multilingual MiniLM L12 v2.
- Retrieval : Top K = 4.
- Framework : RAGAS 0.4.4.
- Evaluation locale sans API payante.

## Dataset

Le dataset contient 50 questions :

- 45 questions avec une reponse attendue dans le corpus.
- 5 questions hors corpus.

Fichier : mlops/datasets/evaluation_dataset.json

## Metriques RAGAS

| Metrique | Description | Score |
|---|---|---:|
| Faithfulness | Fidelite de la reponse au contexte | 66.31 % |
| Answer Relevancy | Pertinence de la reponse | 73.71 % |
| Context Precision | Pertinence des passages recuperes | 65.04 % |
| Context Recall | Couverture des informations attendues | 71.34 % |

## Resultats complementaires

- Questions traitees : 50.
- Erreurs techniques : 0.
- Questions avec scores RAGAS valides : 41 sur 45.
- Couverture RAGAS : 91.11 %.
- Questions answerable sans contexte : 4.
- Refus initialement detectes : 3 sur 5.
- Refus detectes apres correction du detecteur : 5 sur 5.
- Duree de l'evaluation complete : environ 46 min 31 s.

La correction du taux de refus a ete realisee hors ligne
sur les reponses deja sauvegardees.
Les scores RAGAS originaux restent inchanges.

## Installation

```powershell
python -m venv .venv-ragas

& ".\.venv-ragas\Scripts\python.exe" -m pip install -r mlops/requirements-ragas.txt

ollama pull qwen2.5:3b
ollama pull qwen2.5:7b
```

## Prerequis

Ollama doit etre disponible et le corpus EMSI doit etre
indexe dans ChromaDB.

## Evaluation complete

```powershell
$env:RAGAS_JUDGE_MODEL = "qwen2.5:7b"

& ".\.venv-ragas\Scripts\python.exe" mlops/evaluate_ragas.py --top-k 4
```

## Test rapide

```powershell
& ".\.venv-ragas\Scripts\python.exe" mlops/evaluate_ragas.py --top-k 4 --limit 1
```

## Evaluation des questions hors corpus

```powershell
& ".\.venv-ragas\Scripts\python.exe" mlops/evaluate_ragas.py --top-k 4 --outside-only
```

## Integration CI/CT

Le workflow GitHub Actions valide le dataset et execute
les tests automatiques MLOps sans necessiter Ollama.

```powershell
python -S mlops/validate_ci.py
python -m pytest mlops/tests --no-cov -q
```

Resultat local : 42 tests reussis sur 42,
dont 12 tests du detecteur de refus.

Les quatre metriques RAGAS sont calculees localement,
et non dans le workflow CT leger.

## Rapports

Dossier : mlops/reports/final_ragas/

- summary.json : metriques globales originales.
- results.json : resultats detailles.
- results.csv : resultats exploitables dans Excel.
- refusal_review.json : recalcul du taux de refus.

## Tracabilite

- Version des dependances.
- Empreinte SHA256 du dataset.
- Commit Git de reference.
- Etat du repertoire de travail.
- Configuration du modele evaluateur.
- Checkpoints pendant l'evaluation.

## Limites et perspectives

- Les scores RAGAS sont calcules sur 41 questions evaluables.
- Les scores du modele evaluateur peuvent varier.
- Le detecteur de refus est heuristique et necessite
  une verification humaine.
- Top K = 4 est la configuration de reference retenue,
  sans comparaison RAGAS complete avec les autres valeurs.
- Certaines interfaces RAGAS utilisees sont depreciees.
- Le rapport initial a ete produit avant le commit final.
- La validation distante GitHub Actions reste a effectuer.

Les prochaines ameliorations concernent la recherche
documentaire, la couverture du corpus et la fidelite
des reponses generees.
