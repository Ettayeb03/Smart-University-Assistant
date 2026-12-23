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

## Mesures GPU Docker — rapport définitif du 23 décembre 2026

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

**Couverture : 8/8 scénarios terminés, 7087 requêtes HTTP, 1197 appels IA comptabilisés, 0 erreur JMeter et 4/8 scénarios conformes aux trois seuils.** Tous les P95 non-IA sont sous 500 ms; Load10, Stress, Spike et Endurance excèdent le seuil IA 15 000 ms. Les HTTP 401/422 attendus peuvent constituer des succès JMeter; cela ne valide pas la qualité des réponses RAG. P95 simple = maximum des P95 par endpoint non-IA; P95 IA = maximum des P95 des libellés de chatbot valides, hors invalides et hors sujet.

Cold/Warm : modèle déchargé avant exécution; cold 8 097 ms (1 appel), warm 1 025,1 ms (3 appels), sans redémarrage backend ni index. Ces faibles effectifs restent indicatifs. Le modèle Ollama a déclaré 2 163 568 803 octets en VRAM sur 2 163 568 803 octets. La réservation GPU a été confirmée par l'API Ollama IPv6 Docker. L'accès CLI au pipe Docker reste restreint dans l'environnement d'exécution. Les mesures n'incluent pas la qualité RAGAS.

## Endurance — preuve de terminaison

- Exécution `endurance_122411`, 10 utilisateurs, ramp-up 60 s, durée programmée 1 800 s. Fin normale et drainage des derniers appels : 30 min 16 s selon le résumé JMeter; 10 threads démarrés et 10 terminés, 0 actif.
- 5037 requêtes HTTP, 842 appels IA, 0 erreur; P95 simple maximal 120.9 ms, P95 IA 76838.55 ms; débit 2.776 req/s. Verdict : **NON CONFORME** (seul seuil IA en échec).
- 363 observations de chargement intégral du modèle en VRAM. Le JTL, `statistics.json`, `statistics.csv`, `html/index.html` et `resource_monitor.jsonl` existent localement; dashboard JMeter généré normalement. SHA-256 du JTL : `b47725ca3043d191e8b87ec495aa95eb3c44c399e1bf8dd64b514274e29e2e7c`.

## Comparaison et analyse

Sur la même version applicative, P95 IA CPU → GPU : Load 2, 64,145 → 5,808 s (−90,9 %); Load 5, 151,037 → 12,088 s (−92,0 %). La réservation NVIDIA optionnelle améliore nettement ces profils. Aucun des quatre profils haute charge n'atteint le SLA IA malgré 0 % d'erreurs et des endpoints simples rapides. Suspecter la file d'attente ou la concurrence d'inférence Ollama, mais aucune causalité interne n'est démontrée par ces JTL. Recommander un profilage de la concurrence et des temps de génération, puis une nouvelle campagne contrôlée si l'application ou RAGAS modifie le pipeline. Éviter les évaluations concurrentes sur le même GPU. Aucun réglage pour masquer les dépassements n'a été effectué.

## Preuves et traçabilité

- [CSV des mesures](docker_metrics.csv), [JSON détaillé et empreintes JTL](docker_metrics.json), [rapport HTML et graphique CPU/GPU](docker_metrics.html) (télécharger pour ouvrir localement). Générés à partir des JTL complets par `build_docker_evidence.py`.
- Stress `stress_113522` (10 utilisateurs, 300 s), 742 requêtes, 67 observations GPU. Spike `spike_122033` (5 + 5 utilisateurs, 180 s programmées, drainage final), 124 requêtes, 43 observations GPU. Le profil Spike est plus important que le profil d'orchestration du dépôt (2 + 3), sans modification des JMX. L'ancien Spike `spike_114101` interrompu lors d'une coupure Windows est exclu. Docker a été rétabli avant les deux derniers scénarios.
- Les historiques CPU et du 20 décembre sont distincts de la campagne finale Docker GPU. Seuls les agrégats et empreintes sont publiés; aucun JTL brut, compte de test, URL de conversation ou secret.
- PR #12 fermée à la demande du responsable, sans fusion. Les preuves restent dans `feature/jmeter-final-validation`.

**Bilan définitif : campagne JMeter exécutée à 100 % et documentée; conformité SLA globale NON ACQUISE.** Ne pas assimiler la réussite des checks CI ni la fermeture de la PR à un respect intégral des seuils. Aucun changement des plans JMX, des seuils, du backend, des workflows ou des volumes.
