# Smart University Assistant EMSI — tests JMeter
**Responsable : Ettayeb BENCHEKROUNE — EMSI.**

## Installation
Ce dossier seul doit être placé dans `tests/performance/` à la racine du projet. Il ne change ni backend/frontend, ni Docker, ni MLflow, ni les workflows GitHub Actions. Java 21 et Apache JMeter 5.6.3 ont été détectés sur la machine. JMeter est dans Downloads, non ajouté au PATH. Depuis la racine du projet :
```powershell
. .\tests\performance\scripts\setup_jmeter.ps1
# Si nécessaire :
# . .\tests\performance\scripts\setup_jmeter.ps1 -JMeterHome 'C:\outils\apache-jmeter-5.6.3'
# Dépendances facultatives pour visuels et monitoring :
python -m pip install matplotlib psutil
```
Pour démarrer le backend, dans un terminal séparé, depuis la racine du dépôt :
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
PostgreSQL (port 5433 par défaut), Ollama (11434), le modèle Ollama configuré (défaut qwen2.5:3b), les embeddings et la collection Chroma alimentée doivent être opérationnels. Ne pas réindexer ni télécharger de modèles pour un simple smoke test. Vérifier l'URL Ollama et la configuration locale sans publier le fichier .env.

## Lancer
```powershell
.\tests\performance\scripts\run_tests.ps1 -Scenario smoke
.\tests\performance\scripts\run_tests.ps1
```
Pour les scénarios authentifiés, utiliser exclusivement une base de test et des comptes étudiants dédiés déjà créés. Le scénario crée et supprime ses propres conversations (si échec avant le DELETE, des conversations JMeter peuvent subsister). Le login est effectué à chaque parcours pour renouveler le JWT et mesure aussi le coût d'authentification. Les utilisateurs réels sont exclus.
Créer `data/users.csv` à partir de `data/users.example.csv` avec une ligne par thread, identifiants distincts. Format simple email,password sans guillemets, ni saut de ligne ; éviter les virgules dans les identifiants et les mots de passe. Conserver ce fichier hors Git.
Pour un seul compte, on peut aussi fournir JMETER_TEST_EMAIL et JMETER_TEST_PASSWORD par variables d'environnement de la session (ne jamais les committer).
```powershell
.\tests\performance\scripts\run_tests.ps1 -Scenario functional -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
.\tests\performance\scripts\run_tests.ps1 -Scenario load -Users 2 -Ramp 5 -Duration 60 -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
.\tests\performance\scripts\run_tests.ps1 -Scenario load -Users 5 -Duration 300 -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
# Charge prolongée ou élevée : uniquement si les mesures précédentes sont satisfaisantes.
.\tests\performance\scripts\run_tests.ps1 -Scenario stress -Users 10 -Duration 300 -AllowHeavy -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
.\tests\performance\scripts\run_tests.ps1 -Scenario endurance -Users 10 -Duration 1800 -AllowHeavy -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
.\tests\performance\scripts\run_tests.ps1 -Scenario spike -Users 5 -SpikeExtra 45 -SpikeDelay 60 -SpikeDuration 60 -Duration 180 -AllowHeavy -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
.\tests\performance\scripts\run_tests.ps1 -Scenario cold_warm -AuthorizedTestEnvironment -UsersFile .\tests\performance\data\users.csv
```
Avant cold/warm, redémarrer manuellement le backend de test et vérifier l'état du modèle Ollama. Le plan ne redémarre pas les services. Le premier appel est un cold start applicatif seulement si le service RAG n'a jamais été invoqué depuis le redémarrage ; Ollama peut déjà être chaud.

### Profils
| Plan | Profil initial | Alternatives |
|---|---|---|
| Smoke | 1 thread, 3 requêtes | avant chaque déploiement |
| Functional | 1 thread, 1 parcours | base de test |
| Load | 5 threads / 5 min | 10 / 25 / 50 après validation |
| Stress | 10 threads / 5 min | exécutions successives 25 / 50 / 75 / 100 |
| Endurance | 10 threads / 30 min | 20 après validation |
| Spike | 5 + 45 threads, pic 60 s | commencer plus bas : 2 + 3 |
| Cold/Warm | 1 premier appel + 3 chauds | redémarrage avant chaque répétition |

JMeter utilise un modèle fermé : un thread attend sa réponse avant d'envoyer la suivante. Le stress est une série de paliers par exécution (pas de lancement automatique). Le plan s'arrête sur erreurs au niveau thread ; le stress a aussi un seuil d'arrêt global de 20 % après 20 échantillons, à surveiller manuellement. Arrêter en cas de RAM > 90 %, GPU saturé durablement, ou erreurs répétées. L'IA peut dépasser 15 s à froid.

## GUI et CLI
Ouvrir JMeter via `jmeter.bat`, ouvrir le JMX, renseigner les propriétés à l'ouverture avec -J :
```powershell
& "$env:JMETER_HOME\bin\jmeter.bat" -t .\tests\performance\test_plans\01_smoke_test.jmx -Jhost=127.0.0.1 -Jport=8000
```
Pour les plans authentifiés, fournir -Jusers_file et -Jquestions_file avec chemins absolus. Le runner le fait automatiquement. En GUI, ne lancer que de faibles charges ; ajouter temporairement View Results Tree si besoin, puis le retirer avant toute mesure. **Ne pas l'utiliser sur des données sensibles.**

Exemple CLI direct smoke (choisir un dossier report inexistant) :
```powershell
& "$env:JMETER_HOME\bin\jmeter.bat" -n -t .\tests\performance\test_plans\01_smoke_test.jmx -q .\tests\performance\config\jmeter.properties -l smoke.jtl -e -o smoke-report
```
Le JTL ne stocke ni corps, ni en-têtes. Les rapports sont locaux et ignorés par Git. Le runner crée un répertoire horodaté, un JTL, le dashboard HTML et les statistiques CSV/JSON (graphiques si matplotlib installé). Si JMeter échoue, aucune mesure valide n'est déclarée. Les scripts retournent un échec sur absence d'échantillons ; ajouter -EnforceThresholds pour rendre les seuils bloquants.
```powershell
python .\tests\performance\scripts\analyze_results.py chemin\results.jtl --output comparaison
python .\tests\performance\scripts\analyze_results.py profil5\results.jtl profil10\results.jtl --output comparaison
.\tests\performance\scripts\generate_reports.ps1 -Jtl chemin\results.jtl -Output nouveau-report
python .\tests\performance\scripts\monitor_resources.py --output ressources.csv --duration 300 --pid 1234
```
Remplacer 1234 par le PID du backend de test ; CPU/RAM globaux et consommation du processus, GPU facultatif via nvidia-smi. Surveillance dans une console séparée, arrêt manuel Ctrl+C. Ne pas confondre CPU du processus et CPU global.

## CI/CD et Docker
Exécuter le smoke non interactif après démarrage et attente de /health. Paramètres `-Protocol`, `-Server`, `-Port` permettent de viser un environnement de test Docker accessible depuis Windows ; `-AuthorizedTestEnvironment` requis hors localhost. Les autres étudiants pourront appeler le runner PowerShell dans leurs pipelines et conserver les rapports comme artefacts. Prévoir un runner Windows et les comptes de test sous forme de secrets. Aucun workflow n'est créé.

## Limites
Le test observe l'API FastAPI, pas le rendu Streamlit. /health n'interroge ni PostgreSQL, ni Chroma, ni Ollama. Le modèle peut renvoyer un refus documentaire avec HTTP 200 ; l'assertion fonctionnelle exige des sources sur la question d'admission, sans garantir la vérité sémantique. Les questions PFA/PFE/examens ne figurent pas explicitement dans le corpus EMSI analysé : une absence d'information est acceptable. Le dataset principal contient seulement les questions valides ; les erreurs sont testées dans le fonctionnel séparé. La disponibilité calculée est un taux de succès des requêtes mesurées, non un SLA de disponibilité temporelle.

## Exécution automatisée (mise à jour)
Avec le backend local en fonctionnement, PostgreSQL et Ollama démarrés, vous pouvez utiliser la base actuelle **uniquement après autorisation**. Le script utilise la vraie route /auth/register et des identifiants jmeter-... générés aléatoirement. Il stocke les comptes uniquement dans data/users.csv (ignoré par Git). Si des comptes existent, ils sont vérifiés via login. Aucun compte existant n'est supprimé.

```powershell
.\tests\performance\scripts\complete_jmeter.ps1 -AuthorizedTestEnvironment -EnforceThresholds
```

Le premier appel cold est valable uniquement après redémarrage du backend et sans appels RAG préalables. Utiliser -SkipCold si le backend est déjà chaud. L'option -EnforceThresholds interrompt la progression si une limite indicative est dépassée ; ne pas augmenter la charge avant d'examiner le problème.

Pour relancer sans créer de nouveaux comptes : 
```powershell
.\tests\performance\scripts\run_all_tests.ps1 -AuthorizedTestEnvironment -EnforceThresholds
```

Pour inclure stress, spike et endurance, après validation et surveillance des ressources :
```powershell
.\tests\performance\scripts\run_all_tests.ps1 -AuthorizedTestEnvironment -AllowHeavy -EnforceThresholds -SkipCold
```

Le runner lit les seuils de config/thresholds.json, préserve les valeurs initiales et enregistre les paramètres de chaque exécution dans run_metadata.json. La synthèse PERFORMANCE_SUMMARY.md est régénérée depuis les JTL réels. L'analyse smoke est actualisée à partir de l'exécution du 20/12/2026. Aucun résultat non mesuré n'est présenté comme réel.

