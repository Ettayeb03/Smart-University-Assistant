# Stratégie des tests
## Architecture vérifiée
Frontend Streamlit (requests, session_state, cookie d'authentification côté interface) → API FastAPI (Pydantic) → SQLAlchemy/PostgreSQL (conversations, messages, comptes) et RAG → sentence-transformers paraphrase-multilingual-MiniLM-L12-v2 → ChromaDB persistant → Ollama qwen2.5:3b (par défaut). Le service RAG est initialisé à la demande sous verrou. Le serveur mémorise les derniers messages, filtre les distances cosinus (0,72 par défaut), limite top_k effectif à 4 et sollicite Ollama en non-streaming. Certains résumés documentaires suivent un autre chemin.

## Contrats utilisés
| Méthode et route | Attendu |
|---|---|
| GET /health | 200 status=healthy |
| GET / | 200 status=running |
| POST /auth/login | 200 email/password JSON, access_token, token_type |
| GET /auth/me | 200 Bearer JWT ; 401 hors session |
| POST /chat/conversations | 201 title, id |
| GET /chat/conversations | 200 liste appartenant à l'utilisateur |
| POST /chat/ask | 200 question, top_k, conversation_id ; answer, sources, conversation_id |
| GET /chat/conversations/{id}/messages | 200 liste avec rôles user/assistant |
| GET /documents | 200 liste |
| POST /chat/ask (question vide) | 422 |
| DELETE /chat/conversations/{id} | 200 message |
Le plan de charge est un parcours étudiant, sans opérations d'administration. L'identifiant est extrait dynamiquement, un compte et un JWT par thread. La suppression ne cible que l'identifiant créé pendant le test.

## Critères
Taux d'erreur < 1 %, taux de succès > 99 %, P95 simple < 500 ms, P95 IA < 15 s hors cold start. Seuils initiaux à calibrer, non garantis. Ne pas additionner TX et HTTP ; les transactions décrivent un parcours complet. Les tests fonctionnels incluent HTTP 401 et 422 attendus qui ne doivent pas être considérés comme des erreurs si conformes. Profils lourds désactivés par défaut dans le runner.

## Analyse
Comparer les mêmes profils et le même matériel. Documenter temps de réponse, erreurs, percentiles, débit, mémoire et utilisation GPU. Faire plusieurs répétitions. Distinguer un refus de retrieval d'une génération réelle ; le temps des composants internes ne peut pas être séparé sans instrumentation supplémentaire.
