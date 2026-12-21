# Analyse finale des performances — Smart University Assistant EMSI

Responsable : Ettayeb BENCHEKROUNE. Résultats extraits des JTL et statistiques locales.
Windows, Java 21, Apache JMeter 5.6.3, NVIDIA Quadro RTX 3000 (6 Go).
FastAPI, PostgreSQL, RAG ChromaDB, sentence-transformers et Ollama.

## Résultats des exécutions

| Exécution | Profil | Threads | HTTP | Échec | P95 global ms | P95 chatbot ms | Débit HTTP/s | Seuils |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 20261220_230817_364_smoke | smoke | ? | 3 | 0 | 69.7 | — | 1.77 | Respectés |
| 20261220_232056_020_smoke | smoke | 1 | 3 | 0 | 42.6 | — | 2.21 | Respectés |
| 20261220_232109_638_cold_warm | cold_warm | 1 | 13 | 0 | 71060.0 | — | 0.07 | Respectés |
| 20261220_232423_097_functional | functional | 1 | 4 | 1 | 122.0 | 124.0 | 7.49 | Dépassés |
| 20261220_232658_708_smoke | smoke | 1 | 3 | 0 | 43.4 | — | 3.24 | Respectés |
| 20261220_232708_100_functional | functional | 1 | 12 | 0 | 1813.9 | 3872.0 | 2.53 | Respectés |
| 20261220_232722_860_load | load | 2 | 92 | 0 | 20182.6 | 28608.0 | 0.69 | Dépassés |
| 20261220_233131_636_load | load | 5 | 422 | 0 | 8106.0 | 11491.0 | 3.27 | Respectés |
| 20261220_234002_588_load | load | 10 | 442 | 0 | 18535.6 | 22983.4 | 3.26 | Dépassés |
| 20261220_234229_751_stress | stress | 10 | 1065 | 0 | 18774.6 | 22513.1 | 3.34 | Dépassés |
| 20261220_234759_230_spike | spike | 10 | 608 | 0 | 11996.7 | 22880.3 | 3.23 | Dépassés |
| 20261220_235116_967_endurance | endurance | 10 | 4563 | 0 | 27965.5 | 34916.7 | 2.49 | Dépassés |

Les transactions TX ne sont pas additionnées aux requêtes HTTP. Le seuil IA est 15 s, le seuil simple 500 ms et le taux d’erreur attendu < 1 %. Les dépassements sont conservés comme résultats, pas masqués.

## Cold/Warm

- Mesure 1 : premier appel 172.850 s ; moyenne warm 3.173 s.

Le premier appel dépend de l’état du modèle et du service RAG. L’API ne rend pas séparément les durées de retrieval et génération ; le TTFT ne peut pas être déduit.

## Surveillance des ressources

| Exécution | Échantillons | CPU max % | RAM max % | GPU max % | VRAM max MiB | Backend RSS max MiB |
|---|---:|---:|---:|---:|---:|---:|
| 20261220_234002_588_load | 29 | 49.5 | 58.2 | 97.0 | 2171.0 | 1374.3 |
| 20261220_234229_751_stress | 65 | 96.9 | 58.9 | 97.0 | 2171.0 | 1380.7 |
| 20261220_234759_230_spike | 39 | 46.5 | 58.3 | 97.0 | 2171.0 | 1370.7 |
| 20261220_235116_967_endurance | 362 | 93.4 | 59.2 | 99.0 | 2172.0 | 1329.5 |

## Conclusion et limites

Profils sans exécution avec zéro erreur et rapport HTML : aucun.
Les profils stress et spike sont limités par le nombre de comptes dédiés et le matériel. Une mesure réussie à faible charge ne valide pas 25, 50 ou 100 utilisateurs.
Les jeux de questions peuvent produire des réponses RAG ou des refus documentaires; contrôler la comparabilité avant d’attribuer une variation de P95 à la concurrence.
Recommandations : préchauffer le RAG, mesurer plusieurs répétitions, surveiller la file Ollama et la mémoire GPU, calibrer les seuils seulement à partir des données.
La base courante n’est utilisée que sur autorisation; les comptes de test restent dédiés. Des conversations peuvent subsister si le parcours est interrompu avant le DELETE. Aucun compte réel n’est supprimé.
