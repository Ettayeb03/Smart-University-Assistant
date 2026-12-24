# Demo Video Script

Use the live local application and the real repository screenshots only. Confirm the app, database, Ollama, and index are available before recording. Each member should speak in their own words. Individual implementation ownership must be confirmed by the group; this script assigns speaking segments only.

## Five-minute version

| Time | Speaker | Screen and transition | Script |
|---|---|---|---|
| 0:00–0:35 | Ettayeb Benchekroune | Title slide, then login | “Hello, we are presenting Smart University Assistant for the Generative Artificial Intelligence module, supervised by Professor Zouhair Elamrani Abou Elassad. Our group is Ettayeb Benchekroune, Taha El Bal, and Ilyass Sekouni. We built a conversational way to explore public EMSI information.” |
| 0:35–1:10 | Ettayeb | Login, then assistant | “University information is spread across pages and documents. Our goal is to retrieve supporting passages before a language model writes an answer, and to show source links so a student can check the result.” |
| 1:10–2:00 | Taha El Bal | Architecture diagram | “The Streamlit frontend calls a FastAPI API. PostgreSQL stores users and conversation data. For a question, the backend invokes the RAG service, which uses Sentence Transformers, a persistent ChromaDB index, and a local Ollama model, Qwen 2.5 3B.” |
| 2:00–2:40 | Taha | RAG flow slide or code-free diagram | “The corpus is extracted and split into overlapping chunks. The embedding model represents those chunks as vectors. ChromaDB retrieves close passages for a question. The prompt includes the retrieved context and recent conversation history. Ollama generates the answer from this evidence; if retrieval finds no usable context, the service can respond that no documents are indexed or return no supported answer.” |
| 2:40–4:25 | Ilyass Sekouni | Live assistant: ask campus question, show sources, start second conversation, open history | Ask “Which cities have EMSI campuses?” Read the generated response and show its source links. Then ask “How can a candidate apply?” and show the saved conversation title/history. Do not claim a result that is not visible in the live run. |
| 4:25–5:00 | Ilyass | Admin pages if available, then closing slide | “The application also has role-aware administration for users and PDF/TXT documents. Our next steps are to confirm contribution details, record the complete demo, and publish the video link. Thank you.” |

## Eight-minute version

| Time | Speaker | Screen and transition | Script |
|---|---|---|---|
| 0:00–0:50 | Ettayeb Benchekroune | Title slide, login | Introduce the module, supervisor, group, and project. Explain that this is a local application for university information. |
| 0:50–1:40 | Ettayeb | Problem and objectives slide | Explain that students may need to search across several information pages. State the goals: conversational access, evidence-grounded responses, source links, and account/conversation persistence. |
| 1:40–2:40 | Taha El Bal | Architecture diagram | Walk through Streamlit, FastAPI, PostgreSQL, the RAG service, ChromaDB, Sentence Transformers, and Ollama/Qwen 2.5 3B. Explain that PostgreSQL and Ollama run as local services. |
| 2:40–3:45 | Taha | RAG pipeline diagram | Describe document extraction, 800-character chunks with 120-character overlap, normalized embeddings, cosine retrieval, top-four passage limit, prompt context, generation, and source metadata. Mention model downloads and corpus freshness as limitations. |
| 3:45–6:45 | Ilyass Sekouni | Live app | Sign in with a prepared demo account. Ask “Which cities have EMSI campuses?” and inspect the answer and source links. Ask “What engineering programmes are offered?” Show conversation history and titles. If the admin account and page are available, briefly open user/document management and show the upload interface. Do not reveal real personal data. |
| 6:45–7:30 | Ilyass | Screenshots or repository structure | Show the existing login, assistant, and dashboard screenshots, then point to the backend, frontend, data, and scripts directories. State that screenshots in the repository predate this recording. |
| 7:30–8:00 | All three | Closing slide | Each member says one concise sentence about the work they can personally verify. Thank the professor and close. |

## Recording checklist
- Use a demo account and sanitized data. Never show credentials or a real user's personal information.
- Verify the generated content and source links on screen before narrating them.
- Show only features that are available in the running build.
- Record each member speaking; confirm individual contribution claims with the group first.
- Upload to Google Drive and set access so the professor can view without requesting permission.
- Replace the README placeholder with the final share link.
