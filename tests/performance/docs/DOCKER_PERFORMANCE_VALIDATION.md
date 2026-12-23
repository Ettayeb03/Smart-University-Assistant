# Validation Docker — JMeter (23 décembre 2026)

## Déploiement testé

- Application : commit `c88fdf03825064f9b6ece77bce53bff07cb24068` (main, après PR #11).
- Apache JMeter 5.6.3, Java 21, plans JMX originaux, 10 comptes étudiants dédiés.
- Corpus web EMSI : 12 documents, 137 passages ChromaDB.
- Ollama : `qwen2.5:3b` (3,1B, Q4_K_M).
- Seuils inchangés : erreurs ≤ 1 %, P95 endpoints simples ≤ 500 ms, P95 IA ≤ 15 000 ms.
- RTX 3000 (6 Go) ; après activation GPU, Ollama a déclaré `size_vram = size = 2163568803` octets.

## Reproduction

Depuis la racine du projet, avec Docker Desktop et NVIDIA/WSL2 :

```powershell
docker compose -f docker-compose.yml -f docker-compose.gpu.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
docker compose exec -T ollama ollama pull qwen2.5:3b
docker compose exec -T backend mkdir -p /app/data/emsi
docker compose cp ./data/emsi/emsi_rag_documents.jsonl backend:/app/data/emsi/emsi_rag_documents.jsonl
docker compose exec -T backend python /app/scripts/index_emsi_rag.py
docker compose restart backend
```

Le corpus doit être présent localement. L'index persiste dans le volume Chroma, et le modèle dans le volume Ollama ; ne pas supprimer ces volumes. Le fichier GPU est optionnel pour ne pas imposer NVIDIA aux postes CPU. Vérifier le modèle chargé avec `docker compose exec ollama ollama ps` (processeur GPU). Les scripts existants dans `tests/performance/scripts/` restent la référence.

## Qualité

- `ruff check backend scripts tests` : zéro erreur.
- `python -m pytest` : 124 tests réussis (4 avertissements de dépréciation). Vérification sur une copie du commit final, dans un environnement de dépendances existant.
- Les sept JMX et les questions CSV restent inchangés.

## Mesures CPU Docker

| Scénario | Requêtes HTTP | Erreurs | P95 IA | Débit global |
|---|---:|---:|---:|---:|
| Smoke | 3 | 0 % | — | 2,91 req/s |
| Fonctionnel | 12 | 0 % | 42,610 s (1 échantillon) | 0,28 req/s |
| Charge 2 utilisateurs (120 s) | 61 | 0 % | 64,145 s | 0,41 req/s |
| Charge 5 utilisateurs (120 s) | 80 | 0 % | 151,037 s | 0,30 req/s |

Le maximum IA atteint 174,050 s à cinq utilisateurs, proche du timeout de 180 s. Les charges plus lourdes CPU n'ont pas été exécutées.

## Mesures GPU Docker

| Scénario | Requêtes HTTP | Erreurs | P95 IA | Seuil |
|---|---:|---:|---:|---|
| Fonctionnel | 12 | 0 % | 1,617 s (1 échantillon) | Conforme |
| Charge 2, 5, 10 utilisateurs | En cours | — | — | — |

Le premier chargement GPU observé sur un prompt direct a pris 89,15 s et ne doit pas être confondu avec la latence à chaud.

Les résultats de cette section seront complétés après les scénarios en cours. Les fichiers JTL bruts, journaux et identifiants de test ne sont pas versionnés.

