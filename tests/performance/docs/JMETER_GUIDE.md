# Guide de soutenance : Apache JMeter
- **Thread Group** : chaque thread simule un utilisateur virtuel, ramp-up répartit le démarrage, durée limite le scénario.
- **HTTP Request Defaults** : centralise protocole, hôte, port et timeouts.
- **Sampler** : envoie une requête HTTP. Les réponses sont contrôlées par les assertions de code et de contrat JSON (Groovy).
- **CSV Data Set Config** : varie les questions EMSI. Les identifiants de compte proviennent d'un fichier séparé privé ou de l'environnement.
- **JSON Extractor** : récupère le JWT et l'identifiant de conversation. Le Header Manager envoie le Bearer.
- **Timer** : simule la réflexion avant l'appel chatbot.
- **Transaction Controller** : agrège les requêtes d'un parcours étudiant ; ne pas le compter avec les requêtes individuelles.
- **JTL** : fichier brut échantillon par échantillon, sans contenu confidentiel.
- **P95** : 95 % des échantillons ont un temps inférieur ou égal à ce seuil ; P99 représente la queue de distribution.
- **Throughput** : requêtes par seconde pendant la fenêtre mesurée ; ce n'est pas le nombre d'utilisateurs.
- **Latency / Connect** : temps jusqu'au début de la réponse / établissement de la connexion ; ne pas les interpréter comme le premier token du modèle.
- **APDEX** : indice de satisfaction selon seuils configurés (500 ms et 15 s), à interpréter selon le type de requête.
- **Cold vs Warm** : première invocation pouvant initialiser RAG et charger le modèle, contre requêtes suivantes. Aucun streaming dans cette API : pas de TTFT mesurable, pas de découpage retrieval/génération sans instrumentation.
- **Smoke / fonctionnel / charge / stress / endurance / spike** : disponibilité, contrats, comportement normal, limites, stabilité dans le temps, variation brutale.

Le dashboard natif JMeter contient les statistiques, erreurs, temps, percentiles, débit, threads actifs, transactions/s. L'outil Python distingue les requêtes HTTP et les transactions et propose des graphiques complémentaires.
