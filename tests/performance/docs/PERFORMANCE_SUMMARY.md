# Synthèse des performances — Smart University Assistant

Responsable : Ettayeb BENCHEKROUNE. Mesures provenant uniquement des fichiers JTL présents.

| Exécution | Profil | Requêtes HTTP | Succès | Erreurs | Moyenne ms | P95 ms | Débit req/s | P95 IA ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 20261220_230817_364_smoke | smoke (1 threads) | 3 | 3 | 0.00% | 28.0 | 69.7 | 1.77 | — |
| 20261220_232056_020_smoke | smoke (1 threads) | 3 | 3 | 0.00% | 17.3 | 42.6 | 2.21 | — |
| 20261220_232109_638_cold_warm | cold_warm (1 threads) | 13 | 13 | 0.00% | 14045.8 | 71060.0 | 0.07 | 147402.5 |
| 20261220_232423_097_functional | functional (1 threads) | 4 | 3 | 25.00% | 72.8 | 122.0 | 7.49 | 124.0 |
| 20261220_232658_708_smoke | smoke (1 threads) | 3 | 3 | 0.00% | 17.3 | 43.4 | 3.24 | — |
| 20261220_232708_100_functional | functional (1 threads) | 12 | 12 | 0.00% | 354.4 | 1813.9 | 2.53 | 3493.9 |
| 20261220_232722_860_load | load (2 threads) | 92 | 92 | 0.00% | 2444.2 | 20182.6 | 0.69 | 28608.0 |
| 20261220_233131_636_load | load (5 threads) | 422 | 422 | 0.00% | 1067.3 | 8106.0 | 3.27 | 11491.0 |
| 20261220_234002_588_load | load (10 threads) | 442 | 442 | 0.00% | 2287.4 | 18535.6 | 3.26 | 22983.4 |
| 20261220_234229_751_stress | stress (10 threads) | 1065 | 1065 | 0.00% | 2318.1 | 18774.6 | 3.34 | 22513.1 |
| 20261220_234759_230_spike | spike (5 threads) | 608 | 608 | 0.00% | 1684.6 | 11996.7 | 3.23 | 22880.3 |
| 20261220_235116_967_endurance | endurance (10 threads) | 4563 | 4563 | 0.00% | 3588.3 | 27965.5 | 2.49 | 34916.7 |

## Couverture

Profils sans mesure : aucun.

Les HTTP 401/422 attendus peuvent être des succès JMeter. Les résultats TX sont exclus pour éviter les doubles comptages. P95 IA agrège les appels chatbot valides, y compris les éventuels refus documentaires; il ne mesure pas séparément la génération.

Une mesure de smoke ne permet pas de conclure sur les performances du RAG. Comparer les charges sur la même configuration et surveiller la RAM/GPU.

## Sources JTL

- Source: `results/20261220_230817_364_smoke/results.jtl`.
  - Échantillon faible (3 requêtes), percentiles indicatifs.
- Source: `results/20261220_232056_020_smoke/results.jtl`.
  - Échantillon faible (3 requêtes), percentiles indicatifs.
- Source: `results/20261220_232109_638_cold_warm/results.jtl`.
  - Échantillon faible (13 requêtes), percentiles indicatifs.
- Source: `results/20261220_232423_097_functional/results.jtl`.
  - Échantillon faible (4 requêtes), percentiles indicatifs.
- Source: `results/20261220_232658_708_smoke/results.jtl`.
  - Échantillon faible (3 requêtes), percentiles indicatifs.
- Source: `results/20261220_232708_100_functional/results.jtl`.
  - Échantillon faible (12 requêtes), percentiles indicatifs.
- Source: `results/20261220_232722_860_load/results.jtl`.
- Source: `results/20261220_233131_636_load/results.jtl`.
- Source: `results/20261220_234002_588_load/results.jtl`.
- Source: `results/20261220_234229_751_stress/results.jtl`.
- Source: `results/20261220_234759_230_spike/results.jtl`.
- Source: `results/20261220_235116_967_endurance/results.jtl`.

## Docker final — 23 décembre 2026 (rapport définitif)

Les mesures précédentes sont historiques. Campagne finale Docker GPU sur `c88fdf03825064f9b6ece77bce53bff07cb24068`, NVIDIA RTX 3000, Ollama qwen2.5:3b. Les seuils restent 1 % d'erreurs, 500 ms P95 simple et 15 000 ms P95 IA.

| Scénario | Requêtes HTTP | Erreurs | P95 simple max (ms) | P95 IA max (ms) | Verdict |
|---|---:|---:|---:|---:|---|
| functional | 12 | 0 % | 100 | 1617 | Conforme |
| load2 | 307 | 0 % | 113.9 | 5808 | Conforme |
| load5 | 410 | 0 % | 95.55 | 12088.4 | Conforme |
| load10 | 442 | 0 % | 104 | 20962.4 | Non conforme |
| cold_warm | 13 | 0 % | 212 | 8097 | Conforme |
| stress | 742 | 0 % | 304.3 | 30839.7 | Non conforme |
| spike | 124 | 0 % | 159.95 | 110851.9 | Non conforme |
| endurance | 5037 | 0 % | 120.9 | 76838.55 | Non conforme |

**Total GPU : 7087 requêtes, 0 erreur JMeter, 8/8 scénarios terminés, 4/8 conformes.** Endurance `endurance_122411` : 10 utilisateurs pendant 30 minutes programmées, fin normale en 30 min 16 s, 5037 requêtes, 842 appels IA, P95 IA 76838.55 ms, 363 observations VRAM complète. Les dépassements IA de Load10, Stress, Spike et Endurance restent documentés. L'ancienne exécution Spike interrompue est exclue. L'exécution de la campagne est terminée, mais la conformité aux SLA n'est pas acquise. La PR #12 reste fermée sans fusion.

Source : [rapport Docker définitif](DOCKER_PERFORMANCE_VALIDATION.md), [JSON et empreintes](docker_metrics.json), [CSV](docker_metrics.csv), [HTML](docker_metrics.html).
