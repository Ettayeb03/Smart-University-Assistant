# Smart University Assistant

## 1. Project Title
**Smart University Assistant — Generative AI Academic Submission**

## 2. Academic Information
- **Module:** Generative Artificial Intelligence
- **Supervisor:** Professor Zouhair Elamrani Abou Elassad
- **Submission deadline:** 25 December 2026, 17:00
- **Group number:** To be confirmed by the group
- **Repository:** https://github.com/Ettayeb03/Smart-University-Assistant/tree/submission/genai

## 3. Project Overview
Smart University Assistant is a university information assistant built around EMSI public information. Students and applicants can ask questions in a conversational interface. The application retrieves relevant passages from its knowledge corpus and uses them to ground a generated answer with source references.

## 4. Problem Statement
University information is spread across pages and documents. Finding a relevant, current answer can require repeated manual searching. This project explores a conversational interface that retrieves supporting material before generating an answer.

## 5. Project Objectives
- Provide a conversational access point to university information.
- Ground generated answers in retrieved documents and expose source links.
- Support user accounts, saved conversations, and administrative document management.
- Demonstrate a locally runnable RAG application using open components.

## 6. Main Features
- Streamlit login and role-aware navigation.
- FastAPI REST backend with JWT authentication and user administration.
- Persistent conversation and message history; conversation titles are based on the first message.
- Admin dashboard, account management, and PDF/TXT document management.
- RAG answers with retrieved sources and a no-context response when the corpus cannot support an answer.
- Local persistent Chroma vector store and local Ollama generation.

## 7. System Architecture
The UI calls the REST API. The API persists accounts, conversations, messages, and document metadata in PostgreSQL. The RAG service uses the local vector store and Ollama.

```mermaid
flowchart LR
  U[Student or administrator] --> UI[Streamlit frontend]
  UI -->|HTTP and JWT| API[FastAPI REST API]
  API --> DB[(PostgreSQL)]
  API -->|question, history| RAG[RAG service]
  API -->|upload and metadata| DOC[Document extraction]
  DOC --> RAG
  RAG --> EMB[Sentence Transformers]
  EMB --> V[(ChromaDB persistent index)]
  RAG -->|prompt with retrieved context| LLM[Ollama: Qwen 2.5 3B]
  LLM --> RAG
  RAG --> API
  API --> UI
```

## 8. Generative AI Architecture
The application uses Sentence Transformers model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` to create normalized multilingual embeddings. Ollama serves `qwen2.5:3b` locally for response generation. Model files are obtained by the respective tools on first use; this repository does not bundle the LLM weights.

## 9. Retrieval-Augmented Generation Pipeline
```mermaid
flowchart LR
  D[EMSI JSONL corpus or admin PDF/TXT] --> X[Extract text]
  X --> C[Normalize and split into 800-character chunks with 120 overlap]
  C --> E[Create normalized embeddings]
  E --> I[(ChromaDB cosine index)]
  Q[User question] --> QE[Embed question]
  QE --> S[Retrieve up to four passages]
  I --> S
  S --> P[Build prompt with evidence and conversation context]
  H[Recent conversation history] --> P
  P --> M[Ollama Qwen 2.5 3B]
  M --> A[Answer and source metadata]
```

## 10. Knowledge Base and Document Processing
The checked-in EMSI corpus is `data/emsi/emsi_rag_documents.jsonl`, one JSON document per line, with text, title, URL, category, language, and collection time. `scripts/index_emsi_rag.py` validates the EMSI host and required fields, chunks the text, generates embeddings, and upserts them into ChromaDB. `scripts/scrape_emsi.py` can refresh public EMSI pages. Admin uploads accept PDF and TXT; processing extracts text with PyMuPDF/pypdf and optional OCR through Tesseract, then indexes the extracted passages for RAG retrieval.

## 11. Embedding Models and Vector Retrieval
Embeddings use the multilingual MiniLM Sentence Transformers model and are normalized. ChromaDB persists under `storage/rag/chroma` and is configured for cosine distance. Retrieval is capped at four passages and uses the configured `RAG_MAX_COSINE_DISTANCE` threshold (0.72 default).

## 12. Large Language Models
Generation uses Ollama's local `qwen2.5:3b` model. Install Ollama separately and run `ollama pull qwen2.5:3b`. The first use of the embedding model may also download model weights from Hugging Face. The app therefore requires network access for initial model acquisition unless the models are already cached.

## 13. Prompt Engineering
The RAG service places retrieved passages and recent conversation context in the generation prompt and instructs the model to answer from the supplied university information. The similarity threshold and top-k bound limit the evidence sent to the model. The system does not guarantee factual correctness; users should follow cited source links.

## 14. Technologies and Frameworks Used
Python 3.11; Streamlit; FastAPI; SQLAlchemy; PostgreSQL; ChromaDB; Sentence Transformers; Ollama; Qwen 2.5 3B; PyMuPDF, pypdf, pytesseract and Pillow; PyJWT and pwdlib/Argon2.

## 15. Project Structure
```text
backend/       API, configuration, persistence models, document and RAG services
frontend/      Streamlit app, authentication, pages and UI components
data/emsi/     EMSI source corpus used for indexing
scripts/       Corpus indexing and public source collection
models/tessdata/ Optional OCR language data referenced by document extraction
docs/          User guide assets and demonstration material
storage/       Runtime uploads and local ChromaDB index (generated locally)
```

## 16. Team Members and Individual Contributions
- **Ettayeb Benchekroune — group representative.** The Git history includes repository merge commits authored under the GitHub account Ettayeb03. The available commit evidence does not establish a complete feature-by-feature responsibility list.
- **Taha El Bal.** A commit on 23 December 2026 is attributed to the GitHub account tahaelbal and concerns RAGAS evaluation and the continuous testing pipeline. Those evaluation/CT contributions are outside this submission's scope.
- **Ilyass Sekouni.** Individual contribution evidence could not be verified from the inspected recent history.
- **Collective contribution:** The application is the result of the group project. The group should confirm individual ownership of application components before submission; no unverified responsibilities are assigned here.

## 17. Prerequisites
- Python 3.11 and Git.
- PostgreSQL 14 or compatible, running locally.
- Ollama installed locally and able to run `qwen2.5:3b`.
- Windows PowerShell (commands below) or a POSIX shell.
- Optional: Tesseract OCR installed and configured for scanned PDF uploads. The current extractor contains a Windows default executable path; set up Tesseract accordingly on other systems.

## 18. Installation and Configuration
From the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Create a local PostgreSQL database, then edit `.env`: set `DB_HOST=localhost`, your local port/name/user/password, and a private random `JWT_SECRET_KEY`. Keep `.env` private. `API_URL` should be `http://127.0.0.1:8000` for local execution. Start Ollama and obtain the model:

```powershell
ollama pull qwen2.5:3b
```

The first embedding model use may download model files. No cloud deployment service is required. PostgreSQL and Ollama are external local services and must be running.

## 19. Local Execution Guide
Initialize tables once:

```powershell
python init_db.py
```

Build the EMSI vector index:

```powershell
python scripts/index_emsi_rag.py
```

Run these in separate PowerShell windows from the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

Open http://localhost:8501. The API interactive documentation is at http://127.0.0.1:8000/docs. On Linux/macOS, use `python3.11 -m venv .venv`, `source .venv/bin/activate`, and `python -m ...` equivalents. GPU is not required by the documented setup; CPU use may be slower. GPU support depends on the locally installed PyTorch build and hardware.

## 20. Application Usage
Create an account from the login screen, sign in, and ask a question such as “Which cities have EMSI campuses?” or “What engineering programmes are available?”. Use the conversation list to resume a saved exchange. Administrators can use the user and document pages to manage accounts and ingest PDF/TXT files. Answers depend on the indexed corpus.

## 21. Application Screenshots
The following screenshots were captured from the application running locally during submission preparation. The administrator name and account data are synthetic demonstration data.

| Login | Assistant | Dashboard |
| --- | --- | --- |
| ![Login](docs/screenshots/submission-login.png) | ![Assistant answer and sources](docs/screenshots/submission-chat-answer.png) | ![Administrator dashboard](docs/screenshots/submission-dashboard.png) |

The document management interface is also captured in [document management](docs/screenshots/submission-documents.png).

## 22. Current Limitations and Future Improvements
- Answers depend on the coverage and freshness of the indexed corpus; retrieval does not guarantee correctness.
- PostgreSQL, Ollama, and initial model downloads require separate local setup.
- OCR requires a compatible Tesseract installation and language data; the current path defaults to Windows.
- The team should verify each member's contribution statement and academic group number.
- Future work could add guided corpus refresh, clearer provenance, and further multilingual coverage.

## 23. Project Presentation and Demo Video
**Demo video URL: [TO BE ADDED]**

The final video must be hosted on Google Drive with sharing permissions that let the professor view it without requesting access. The group still needs to record its own speaking segments, upload the final video, and insert the accessible link. A silent visual storyboard draft is included in the local delivery package; it is a preparation aid and is not the final spoken presentation.

## 24. Source Code Repository
https://github.com/Ettayeb03/Smart-University-Assistant/tree/submission/genai

## 25. Conclusion
Smart University Assistant combines an authenticated university web application with a local retrieval-augmented generation pipeline. It demonstrates how document retrieval can provide context and source links for conversational answers while leaving final verification to the user.
