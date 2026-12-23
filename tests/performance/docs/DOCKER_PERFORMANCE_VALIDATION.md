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

## Mesures GPU Docker — état intermédiaire du 23 décembre 2026

| Scénario | Requêtes HTTP | Erreurs | P95 simple max (ms) | P95 IA max (ms) | Verdict |
|---|---:|---:|---:|---:|---|
| functional | 12 | 0 % | 100 | 1617 | Conforme |
| load2 | 307 | 0 % | 113.9 | 5808 | Conforme |
| load5 | 410 | 0 % | 95.55 | 12088.4 | Conforme |
| load10 | 442 | 0 % | 104 | 20962.4 | Non conforme |
| cold_warm | 13 | 0 % | 212 | 8097 | Conforme |
| stress | 742 | 0 % | 304.3 | 30839.7 | Non conforme |
| spike | 124 | 0 % | 159.95 | 110851.9 | Non conforme |

Le P95 simple est le maximum des P95 par endpoint non-IA. Le P95 IA est le maximum des P95 par libellé de chatbot valide; les réponses attendues invalides/hors sujet ne sont pas prises pour de la génération. Cold/Warm : modèle Ollama explicitement déchargé avant l'exécution; cold 8 097 ms (1 appel), warm 1 025,1 ms (3 appels), backend et index non redémarrés. Ces faibles effectifs restent indicatifs. Le premier chargement GPU observé sur un prompt direct dans une session précédente a pris 89,15 s et n'est pas un résultat JMeter.

Le modèle a déclaré 2 163 568 803 octets en VRAM sur 2 163 568 803 octets pendant Cold/Warm. Les autres mesures GPU précédentes ont été exécutées après activation du même profil GPU. Le port IPv6 Docker publié a été vérifié, indépendamment d'une éventuelle instance Ollama Windows. Accès direct au pipe Docker refusé à l'environnement d'exécution ; l'état actuel des conteneurs n'a pas été réinspecté par CLI.

## Analyse et actions

Sur la même version applicative, P95 IA CPU → GPU : charge 2, 64,145 → 5,808 s (−90,9 %); charge 5, 151,037 → 12,088 s (−92,0 %). À 10 utilisateurs, la latence IA dépasse 15 s malgré 0 % d'erreurs et des endpoints simples rapides : suspicion de contention/attente d'inférence, non démontrée par un profilage interne. Aucun changement backend ni seuil ; la réservation NVIDIA optionnelle est la correction de déploiement validée. Une optimisation de la concurrence Ollama nécessite un benchmark contrôlé et l'accès Docker, sans modifier les plans.

## Preuves

- [CSV des mesures](docker_metrics.csv), [JSON et empreintes JTL](docker_metrics.json), [rapport HTML et graphique CPU/GPU](docker_metrics.html) (télécharger le HTML pour l'ouvrir localement).
- Chaque scénario terminé dispose localement d'un JTL original, de son rapport HTML JMeter et de ses statistiques CSV/JSON. Aucun identifiant de test, URL de conversation ou JTL brut n'est versionné.
- Stress (10 / 300 s) terminé : 742 requêtes, aucune erreur, P95 IA 30 839,7 ms; 67 observations du modèle entièrement en VRAM. Spike (5 + 5 / 180 s), exécution `spike_114101`, a été interrompu : le JTL et la surveillance existent (dernière observation à 115,45 s), mais ni `statistics.json` ni `html/index.html` ne sont présents. Le scénario est exclu des agrégats, sans verdict de conformité. Aucun dossier `endurance_*` ni processus JMeter actif n'a été trouvé lors de la reprise ; le test de 1 800 s n'a pas démarré dans cette campagne. Le profil Spike emploie davantage d'utilisateurs que le script d'orchestration du dépôt (2 + 3), sans modifier le JMX.

**Validation globale non acquise :** Load 10 et Stress ne satisfont pas le seuil IA; Spike est interrompu et Endurance non exécutée. Ne pas fusionner au titre d'une conformité de performance intégrale.

## Reprise et contrôle des preuves — 23 décembre 2026

Le dossier local a été réinspecté après reconnexion Windows. `stress_113522` possède les quatre preuves (JTL, statistiques JSON, HTML JMeter, suivi des ressources). Les trois rapports ont été régénérés avec `build_docker_evidence.py` uniquement à partir des exécutions complètes; les détails Stress par endpoint sont inclus. Le moteur Docker Linux est indisponible (pipe introuvable), et les ports backend 8000 et Ollama IPv6 11434 refusent la connexion. Une tentative de démarrage de Docker Desktop n'a pas rétabli le moteur au moment du contrôle. Aucun test complet n'a été rejoué; aucun résultat de Spike/Endurance n'est imputé. Les seuils, JMX, backend, workflows et volumes restent inchangés.

## Nouvelle exécution Spike et lancement Endurance — 23 décembre 2026

Après rétablissement Docker par l'utilisateur, `spike_122033` a été exécuté intégralement (5 + 5 utilisateurs, 180 s programmées, fin normale avec drainage des appels), avec JTL, JSON, HTML et suivi GPU. 124 requêtes HTTP, 0 erreur, 24 appels IA, P95 simple maximal 159,95 ms, **P95 IA 110 851,9 ms (non conforme)** ; 43 observations du modèle entièrement en VRAM. L'ancien Spike interrompu `spike_114101` reste exclu. Endurance `endurance_122411` (10 utilisateurs, 1 800 s) a démarré et n'est pas encore terminé au moment de cette publication. Les anciennes observations d'arrêt Docker sont historiques. Seuils inchangés; Load10, Stress et Spike ne respectent pas le SLA IA. La PR #12 a été fermée à la demande du responsable, sans fusion; la branche conserve les preuves. La campagne ne peut pas être considérée intégralement validée.
