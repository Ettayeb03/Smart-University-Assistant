# Protocole de validation — Smart University Assistant

Ce document définit des scénarios à exécuter dans un environnement local de test. Les résultats attendus ne sont pas des résultats observés.

| ID | Scénario | Étapes | Résultat attendu | Statut |
| --- | --- | --- | --- | --- |
| T01 | Authentification | Se connecter avec un compte de test actif, puis avec des identifiants incorrects. | Accès accepté pour le compte valide, refus pour des identifiants invalides. | À exécuter |
| T02 | Contrôle des rôles | Accéder à une route d'administration avec un compte non administrateur. | Accès refusé côté API. | À exécuter |
| T03 | Recherche documentaire | Poser une question sur les campus et comparer la réponse avec le corpus. | Réponse conforme aux documents disponibles. | À exécuter |
| T04 | Sources | Contrôler les liens et les extraits cités dans une réponse. | Sources pertinentes et vérifiables. | À exécuter |
| T05 | Contexte | Demander les campus puis poser « Et à Rabat ? ». | La relance est interprétée dans le contexte précédent. | À exécuter |
| T06 | Hors corpus | Poser une question dont la réponse est absente des documents. | L'assistant signale le manque d'information. | À exécuter |
| T07 | Isolation des échanges | Tenter de consulter la conversation d'un autre compte. | La demande est refusée ou la ressource n'est pas accessible. | À exécuter |
| T08 | Documents | Importer un PDF textuel ou un TXT de test (100 Mo maximum). | Le fichier est accepté et l'extraction est vérifiable ; l'indexation doit être vérifiée séparément. | À exécuter |

## Évaluation quantitative à réaliser

Constituer un jeu de questions de référence, conserver les réponses attendues et les sources, puis relever les indicateurs suivants :

- Exactitude : proportion des réponses jugées correctes.
- Pertinence des sources : proportion de réponses avec une source pertinente et vérifiable.
- Latence : temps écoulé entre l'envoi de la question et la réception de la réponse.
- Hallucinations : proportion des réponses contenant une affirmation non étayée par le corpus.
- Abstention appropriée : proportion des questions hors corpus pour lesquelles le système signale le manque d'information.

Documenter la version du corpus, du modèle, les paramètres de recherche et la machine utilisée. Ne pas renseigner de valeurs avant d'avoir exécuté les tests.
