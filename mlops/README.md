# Smart University Assistant – MLOps & MLflow

**Responsable :** Taha El bal  
**Établissement :** EMSI  
**Branche GitHub :** feature/mlflow-mlops

## 1. Objectif

Mettre en place une démarche MLOps pour évaluer, comparer, suivre et versionner le pipeline RAG du Smart University Assistant.

## 2. Technologies utilisées

- Python
- MLflow Tracking
- MLflow Model Registry
- ChromaDB
- Ollama
- Sentence Transformers
- Pandas et NumPy

## 3. Installation

Depuis la racine du projet, dans un environnement Python activé :

```powershell
pip install -r requirements.txt
pip install -r mlops/requirements.txt
```

Configurer également Ollama et les variables d'environnement conformément à la documentation du projet principal.

## 4. Lancement du serveur MLflow

```powershell
mlflow server --backend-store-uri sqlite:///mlops/mlflow.db --default-artifact-root ./mlops/artifacts --host 127.0.0.1 --port 5000
```

Dashboard : http://127.0.0.1:5000

## 5. Indexation des documents

Dans un deuxième terminal, depuis la racine du projet :

```powershell
python scripts/index_emsi_rag.py
```

L'indexation réalisée initialement contient 12 documents et 137 passages.

## 6. Dataset d'évaluation

Le dataset se trouve dans :

`mlops/datasets/evaluation_dataset.json`

Il contient 50 questions :

- 45 questions avec réponses attendues.
- 5 questions hors corpus.

## 7. Évaluation du pipeline RAG

Test rapide :

```powershell
python mlops/evaluate.py --top-k 4 --limit 5
```

Évaluation complète :

```powershell
python mlops/evaluate.py --top-k 4
```

## 8. Comparaison des configurations

```powershell
python mlops/compare_models.py
```

Configurations étudiées : Top K = 1, 2, 3 et 4.

## 9. Métriques d'évaluation

- Keyword Accuracy
- Semantic Similarity
- Source Accuracy
- Refusal Accuracy
- Average Latency
- P95 Latency
- Error Rate

## 10. Résultats obtenus

La configuration Top K = 4 présente les meilleurs résultats parmi les quatre configurations comparées sur les trois métriques suivantes :

| Métrique | Résultat |
|---|---:|
| Source Accuracy | 82,22 % |
| Keyword Accuracy | 54,82 % |
| Semantic Similarity | 0,50434 |

Ces résultats indiquent une amélioration de la récupération documentaire, mais la qualité des réponses reste perfectible.

## 11. Model Registry

Enregistrement du modèle à partir du Run ID correspondant à l'évaluation Top K = 4 :

```powershell
python mlops/register_model.py --run-id VOTRE_RUN_ID
```

Remplacer VOTRE_RUN_ID par l'identifiant de l'expérience disponible dans MLflow.

Nom du modèle : `Smart-University-Assistant-RAG`

La version 2 corrige le problème de localisation de la base ChromaDB rencontré avec la version 1.

## 12. Test du modèle enregistré

```powershell
python -c "import mlflow; import pandas as pd; mlflow.set_tracking_uri('http://127.0.0.1:5000'); model=mlflow.pyfunc.load_model('models:/Smart-University-Assistant-RAG@validation'); print(model.predict(pd.DataFrame({'question':['Dans quelles villes se trouvent les campus EMSI ?']})))"
```

Le modèle nécessite une base ChromaDB indexée et un service Ollama correctement configuré.

## 13. Sécurité et gestion Git

Les fichiers locaux suivants sont exclus du versionnement :

- Variables d'environnement sensibles.
- Environnement virtuel Python.
- Base de données MLflow.
- Artefacts générés automatiquement.
- Cache Python.

## 14. Conclusion

Cette partie MLOps permet d'assurer la traçabilité des expériences, la comparaison des configurations RAG et la gestion des versions du modèle.

La configuration sélectionnée constitue une base pour les futures améliorations et l'intégration CI/CT/CD du projet.