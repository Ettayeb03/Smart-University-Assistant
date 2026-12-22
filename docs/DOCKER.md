\# Docker Deployment – Smart University Assistant



\## 1. Overview



This project uses Docker Compose to deploy the Smart University Assistant application and its supporting services.



The architecture contains five services:



| Service | Technology | Port |

|---|---|---|

| Frontend | Streamlit | 8501 |

| Backend | FastAPI | 8000 |

| Database | PostgreSQL 16 | 5433 |

| LLM Inference | Ollama – Qwen 2.5:3b | 11434 |

| Experiment Tracking | MLflow | 5000 |



All services communicate through a dedicated Docker bridge network.



\## 2. Prerequisites



\- Docker Desktop

\- Docker Compose

\- Git

\- Sufficient disk space for Docker images and the Qwen model



\## 3. Environment Configuration



Create the environment file from the example:



```powershell

Copy-Item .env.example .env

```



Configure the required environment variables in `.env`.



Use strong, unique values for database credentials and JWT secrets. Never commit `.env` to Git.



\## 4. Build and Start



Build the application images:



```powershell

docker compose build

```



Start PostgreSQL, Ollama and MLflow:



```powershell

docker compose up -d db ollama mlflow

```



Download the language model once, if it is not already installed:



```powershell

docker compose exec ollama ollama pull qwen2.5:3b

```



Start the complete application:



```powershell

docker compose up -d

```



Ollama stores downloaded models in a persistent Docker volume, so the model does not need to be downloaded again after ordinary container restarts.



\## 5. Service Verification



Check the status of the containers:



```powershell

docker compose ps

```



Check the backend:



```powershell

Invoke-RestMethod http://localhost:8000/health

```



Check the frontend:



```powershell

Invoke-WebRequest http://localhost:8501/\_stcore/health -UseBasicParsing

```



Check the installed Ollama models:



```powershell

docker compose exec ollama ollama list

```



\## 6. Access the Application



\- Streamlit frontend: http://localhost:8501

\- FastAPI documentation: http://localhost:8000/docs

\- MLflow interface: http://localhost:5000



\## 7. RAG Corpus Initialization



The project includes a script to initialize the document corpus:



```powershell

docker compose exec -e PYTHONPATH=/app backend python /app/scripts/init\_rag\_corpus.py

```



The script extracts and processes available PDF documents, splits their text into chunks and stores the resulting embeddings in the persistent ChromaDB collection `emsi\_documents`.



The current demonstration corpus contains one indexed PDF, with 33 chunks. It is not a complete institutional EMSI document corpus.



This initialization script is separate from the application's document upload workflow.



\## 8. Automated Validation



Run the Docker validation script:



```powershell

powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\validate\_docker.ps1

```



The script checks:



\- Docker Compose configuration.

\- Health status of all five services.

\- Backend, frontend and MLflow HTTP endpoints.

\- PostgreSQL connectivity.

\- Qwen model availability.

\- Frontend-to-backend communication.

\- Backend-to-Ollama communication.

\- Tesseract OCR language availability.

\- ChromaDB collection and indexed chunks.



\## 9. Logs and Shutdown



Display service logs:



```powershell

docker compose logs -f

```



Display logs for one service:



```powershell

docker compose logs -f backend

```



Stop the containers without deleting persistent data:



```powershell

docker compose down

```



Start them again:



```powershell

docker compose up -d

```



Do not use `docker compose down -v` unless intentionally deleting all persistent volumes and their data.



\## 10. Persistent Storage



The deployment uses named Docker volumes:



\- `postgres\_data`: PostgreSQL database files.

\- `ollama\_data`: downloaded language models.

\- `chroma\_data`: ChromaDB vector database.

\- `mlflow\_data`: MLflow tracking data.



The `storage/documents` directory is mounted from the host machine. The `scripts` directory is mounted read-only inside the backend container.



\## 11. MLflow Integration



MLflow is deployed as an independent experiment-tracking service.



It provides a web interface on port 5000. Its deployment does not imply that the application's current RAG or inference pipeline automatically logs experiments to MLflow.



\## 12. Security Considerations



\- Keep `.env` private and excluded from version control.

\- Use strong database passwords and JWT signing secrets.

\- Do not expose internal services publicly without appropriate authentication and network security.

\- Keep Docker images and dependencies updated.

\- Back up persistent volumes before performing maintenance operations.
