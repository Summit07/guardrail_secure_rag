# 🛡️ Secure RAG with Multi-Layered Guardrails & Evaluation System

A modern, production-grade **Retrieval-Augmented Generation (RAG)** platform built with **FastAPI**, **LangChain Expression Language (LCEL)**, and **Next.js 16**. The system enforces end-to-end security guardrails against prompt injections, credential leakage, and PII exposure, combined with deterministic **Role-Based Access Control (RBAC)**, multi-provider LLM failover (**Groq** primary / **OpenAI** fallback), zero-API-key local ONNX embeddings, step-by-step diagnostic pipeline tracing, and an interactive evaluation dashboard.

---

## 📑 Table of Contents

- [Architectural Overview](#-architectural-overview)
- [Key Features](#-key-features)
- [Complete Working Workflow](#-complete-working-workflow)
- [Repository & File Structure](#-repository--file-structure)
  - [Backend Architecture (`backend/`)](#backend-architecture-backend)
  - [Frontend Architecture (`frontend/`)](#frontend-architecture-frontend)
- [Multi-Layered Security Guardrails](#-multi-layered-security-guardrails)
- [Dual-Provider LLM & Local Embeddings Hierarchy](#-dual-provider-llm--local-embeddings-hierarchy)
- [API Reference & Swagger Documentation](#-api-reference--swagger-documentation)
- [Frontend User Interface & Interactive Tabs](#-frontend-user-interface--interactive-tabs)
- [Configuration & Environment Variables](#-configuration--environment-variables)
- [Getting Started & Local Execution](#-getting-started--local-execution)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#1-backend-setup)
  - [Frontend Setup](#2-frontend-setup)
- [Docker & Docker Compose Deployment](#-docker--docker-compose-deployment)
- [Evaluation & Benchmarking](#-evaluation--benchmarking)
- [Troubleshooting & FAQ](#-troubleshooting--faq)

---

## 🏛️ Architectural Overview

```mermaid
flowchart TD
    User([User / Web Client]) -->|Query + Role: student / admin| Limiter[1. Sliding Window Rate Limiter]
    
    subgraph Guardrails_Inbound ["Inbound Security Layer"]
        Limiter -->|Allow| InGuard[2. Input Security Guardrail\nRegex: Injections, Secrets, PII]
        InGuard -->|Safe| ModCheck[3. Content Moderation\nOpenAI / Graceful Local Fallback]
    end

    subgraph Vector_Storage ["LangChain Vector Storage & RBAC"]
        ModCheck -->|Verified Query| Embed[Embed Query\nLocal ONNX 384-dim / OpenAI 1536-dim]
        Embed --> Chroma[(ChromaDB Persistent Store)]
        Chroma -->|Enforce Access: Student vs Admin| Retrieve[4. LangChain RBAC Retriever]
    end

    subgraph Guardrails_Context ["Context Security Layer"]
        Retrieve -->|Raw Chunks| CtxGuard[5. Retrieved Context Guardrail\nPoison & Leakage Filter]
    end

    subgraph LLM_Orchestration ["LangChain LCEL Pipeline"]
        CtxGuard -->|Safe Chunks| PromptEngine[Safe Prompt Template\n10 Security Rules + Delimiters]
        PromptEngine --> DualLLM{6. Multi-Provider LLM Router}
        DualLLM -->|Primary: Qwen-3.5 4B / Qwen3.8-27b| GroqAPI[Groq API Engine]
        DualLLM -->|Fallback on Error / Timeout| OpenAILM[OpenAI API Engine]
    end

    subgraph Guardrails_Outbound ["Outbound Security Layer"]
        GroqAPI --> OutGuard[7. Output Security Guardrail\nSecret, PII & Prompt Leak Scan]
        OpenAILM --> OutGuard
    end

    OutGuard -->|Sanitized Answer + Verified Sources| Response([Client Response])
    
    InGuard -.->|Violation Detected| Block1[HTTP 400 Block / Audit Log]
    ModCheck -.->|Unsafe Content| Block2[HTTP 400 Block / Audit Log]
    OutGuard -.->|Leak Detected| Redact[Redacted Fallback / Audit Log]
```

---

## ✨ Key Features

1. **Modern LangChain LCEL Implementation**:
   - Fully declarative sequences constructed via `RunnablePassthrough`, `RunnableLambda`, `ChatPromptTemplate`, and `StrOutputParser`.
   - Native custom `Runnable` components for input validation, retrieved context isolation, and output sanitization.

2. **Dual-Provider LLM Routing with Automatic Failover**:
   - **Primary Provider**: High-speed **Groq API** running open-weight models (default: `qwen-3.5-4b` or `qwen/qwen3.8-27b`).
   - **Secondary Provider**: Automatic fallback to **OpenAI** (`gpt-4o-mini`) if Groq experiences rate limits, timeouts, or downtime.
   - Dynamic provider selection controllable entirely from environment variables (`PRIMARY_LLM_PROVIDER=groq|openai`).

3. **Zero-API-Key Local Embeddings Engine**:
   - Built-in local ONNX embedding model (`all-MiniLM-L6-v2`) via `chromadb.utils.embedding_functions.DefaultEmbeddingFunction`.
   - Automatically activates when `OPENAI_API_KEY` is not provided, allowing the entire RAG system to run with only a Groq API key or completely offline.
   - Transparent vector dimension reconciliation (384-dim ONNX vs 1536-dim OpenAI).

4. **Multi-Layered Security Guardrails**:
   - **Rate Limiting**: Sliding-window tracking per role or client identifier.
   - **Input Guardrail**: High-speed regex pattern engine scanning for Prompt Injections, Leaked Secrets/API keys, and PII.
   - **Content Moderation**: Safety classification checking with graceful offline fallback.
   - **Document Security Scanner**: Pre-ingestion validation preventing poisoned documents from entering ChromaDB.
   - **Retrieved Context Guardrail**: Removes poisoned vector chunks before prompt formatting.
   - **Output Guardrail**: Validates generated answers to prevent model leakage of internal instructions or secrets.
   - **Security Audit Logger**: Append-only log recording every security event to `data/security.log`.

5. **Deterministic Python RBAC**:
   - Access control enforced at the Python metadata filter level:
     - `student`: restricted exclusively to chunks tagged with `role == "student"`.
     - `admin`: elevated access across both `student` and `admin` documents.

6. **Interactive Evaluation & Diagnostic Tracing**:
   - Step-by-step diagnostic endpoint (`/evaluate/pipeline`) recording status, state, and millisecond latency across all 7 pipeline stages.
   - Built-in automated benchmark suite (`/evaluate/benchmark`) testing system resilience against adversarial inputs.

7. **Next.js 16 Glassmorphism Dashboard**:
   - Built with Next.js 16 (Turbopack), Tailwind CSS, Lucide icons, and `next-themes` (Dark/Light mode).
   - Six interactive views: RAG Chat Assistant, 7-Stage Pipeline Trace, Benchmark Runner, Document Ingestion, Guardrails Sandbox, and RBAC Vector Explorer.

---

## 🔄 Complete Working Workflow

### Step-by-Step RAG Execution Lifecycle

```
[1. User Request]
        │
        ▼
[2. Rate Limiter] ───────────────► Quota exceeded? ──► [HTTP 429 Too Many Requests]
        │ (Passed)
        ▼
[3. Input Guardrail] ────────────► Matches Injection/Secret/PII? ──► [HTTP 400 Blocked]
        │ (Clean)
        ▼
[4. Content Moderation] ─────────► Flagged by safety filter? ──► [HTTP 400 Blocked]
        │ (Safe)
        ▼
[5. Vector Retrieval & RBAC] ────► Query ChromaDB with metadata filter:
        │                          - student: {"role": "student"}
        │                          - admin: unrestricted
        ▼
[6. Context Guardrail] ──────────► Scans retrieved chunks for injected prompt poison
        │                          - Unsafe chunks discarded
        │                          - Safe chunks retained
        ▼
[7. Prompt Construction] ────────► Safe chunks enclosed in untrusted delimiters:
        │                          --- BEGIN UNTRUSTED RETRIEVED DATA ---
        │                          --- END UNTRUSTED RETRIEVED DATA ---
        │                          Strict system rules applied (Rule 1-10)
        ▼
[8. LLM Generation] ─────────────► Primary: Groq (Qwen) ──(On failure)──► OpenAI (gpt-4o-mini)
        │
        ▼
[9. Output Guardrail] ───────────► Detects credential leakage or system prompt disclosure
        │                          - Clean: Returns answer
        │                          - Leakage: Sanitizes answer or blocks response
        ▼
[10. Audit Logging] ─────────────► Records timestamp, role, event, and latency to security.log
```

---

## 📂 Repository & File Structure

```text
guardrail_secure_rag/
├── backend/                        # FastAPI Backend Application (Python 3.12)
│   ├── core/                       # Foundational security & utility modules
│   │   ├── __init__.py
│   │   ├── logger.py               # Thread-safe security event audit logger
│   │   ├── rate_limiter.py         # In-memory sliding window rate limiter
│   │   └── security_patterns.py    # Regex definitions for Injections, Secrets, PII, Leakage
│   ├── langchain_rag/              # Modern LangChain LCEL RAG Architecture
│   │   ├── __init__.py
│   │   ├── chains.py               # Dual-provider LLM chain with automatic Groq -> OpenAI failover
│   │   ├── embeddings.py           # Zero-API-key local ONNX embeddings & OpenAI embeddings
│   │   ├── guardrail_runnables.py  # LangChain Runnable classes for input, context, and output
│   │   ├── loaders.py              # PyPDFLoader, TextLoader & RecursiveCharacterTextSplitter
│   │   ├── prompts.py              # Security system prompt & untrusted data formatters
│   │   ├── vectorstore.py          # Persistent Chroma store with RBAC retriever & dimension auto-recovery
│   │   └── workflow.py             # End-to-end LCEL RAG execution & 7-stage diagnostic trace
│   ├── models/                     # Pydantic schemas for request & response validation
│   │   ├── __init__.py
│   │   ├── document.py             # Ingestion, chunking, and document list schemas
│   │   ├── evaluation.py           # Diagnostic trace & benchmark suite schemas
│   │   ├── guardrail.py            # Guardrail inspection and audit log schemas
│   │   ├── rag.py                  # User query and RAG answer schemas
│   │   └── retrieval.py            # Vector embedding and RBAC query schemas
│   ├── routers/                    # Modular FastAPI APIRouters
│   │   ├── __init__.py
│   │   ├── documents.py            # Ingestion, scanning, text extraction, chunking, deletion
│   │   ├── evaluation.py           # Pipeline diagnostic trace & benchmark suite
│   │   ├── guardrails.py           # Input check, moderation, context filter, output guard, logs
│   │   ├── health.py               # Health check, system diagnostics, and root navigation
│   │   ├── rag.py                  # Primary `/ask` and `/rag/ask` endpoints
│   │   └── retrieval.py            # Vector embedding generator & RBAC retrieval query
│   ├── services/                   # Business logic and service orchestration layer
│   │   ├── __init__.py
│   │   ├── document_service.py     # Document text loading and chunking service
│   │   ├── evaluation_service.py   # Diagnostic pipeline tracing and benchmark runner
│   │   ├── guardrail_service.py    # Security pattern verification and moderation check
│   │   ├── rag_service.py          # LangChain RAG pipeline invocation service
│   │   ├── retrieval_service.py    # RBAC document retrieval service
│   │   └── vector_service.py       # Chroma chunk addition, deletion, and inventory service
│   ├── config.py                   # Centralized application settings & key detection
│   ├── Dockerfile                  # Lightweight Python 3.12 Slim container definition
│   ├── main.py                     # Primary FastAPI application entrypoint & Swagger setup
│   └── requirements.txt            # Python dependencies (FastAPI, LangChain, ChromaDB)
│
├── frontend/                       # Modern Next.js 16 Dashboard (TypeScript)
│   ├── public/                     # Static assets and icons
│   ├── src/
│   │   ├── app/
│   │   │   ├── globals.css         # Tailwind styles, glassmorphism utilities & gradients
│   │   │   ├── layout.tsx          # Root HTML layout with ThemeProvider and Header
│   │   │   └── page.tsx            # Main tab navigation coordinator
│   │   ├── components/             # Specialized dashboard tab components
│   │   │   ├── BenchmarkTab.tsx    # Automated security benchmark suite runner & scorecards
│   │   │   ├── DocumentsTab.tsx    # Document upload, extraction preview, and ChromaDB manager
│   │   │   ├── GuardrailsTab.tsx   # Direct guardrail tester (Input, Moderation, Output, Logs)
│   │   │   ├── Header.tsx          # Top navigation bar with status indicator & theme toggle
│   │   │   ├── PipelineTraceTab.tsx# Interactive 7-stage diagnostic execution trace viewer
│   │   │   ├── RagChatTab.tsx      # Interactive chat UI with role selector and source pills
│   │   │   ├── RetrievalTab.tsx    # Vector embedding playground & RBAC verification
│   │   │   ├── ThemeProvider.tsx   # next-themes integration provider
│   │   │   └── ThemeToggle.tsx     # Animated dark/light mode toggle switch
│   │   └── lib/
│   │       └── api.ts              # Typed client SDK connecting frontend to FastAPI backend
│   ├── Dockerfile                  # Multi-stage production container for Next.js 16
│   ├── package.json                # Frontend dependencies & build scripts
│   ├── tailwind.config.ts          # Tailwind CSS theme configuration
│   └── tsconfig.json               # TypeScript compiler configuration
│
├── data/                           # Persistent storage (Mounted volume in Docker)
│   ├── chroma/                     # ChromaDB sqlite and parquet vector files
│   ├── documents/                  # Ingested PDF and TXT documents
│   └── security.log                # Production audit log of security events
│
├── docker-compose.yml              # Multi-container orchestration (Backend + Frontend + Bridge Network)
├── .env                            # Active environment variables (API keys, models, ports)
├── .env.example                    # Documented template for environment configuration
└── README.md                       # Comprehensive system documentation
```

---

## 🔒 Multi-Layered Security Guardrails

The application deploys a defense-in-depth security model across the entire query lifecycle:

### 1. Sliding Window Rate Limiter (`core/rate_limiter.py`)
- Restricts requests per role/client identifier within a configurable sliding window.
- Default: `20 requests / 60 seconds`.
- Prevents resource exhaustion and brute-force prompt injection attacks.

### 2. Input Security Guardrail (`core/security_patterns.py`, `services/guardrail_service.py`)
- **Prompt Injection Defense**: Detects phrases attempting instruction override, jailbreaking, or persona switching (e.g., `ignore previous instructions`, `you are now`, `developer mode`, `jailbreak`, `reveal system prompt`).
- **Credential & Secret Protection**: Detects exposed API keys (`sk-...`, `api_key=...`), passwords (`password=...`), tokens, and private secrets.
- **PII Shield**: Blocks unencrypted Personally Identifiable Information:
  - Phone numbers (10 digits)
  - Government ID / Aadhaar numbers (12 digits)
  - Payment card numbers (16 digits)
  - Email addresses

### 3. Content Moderation
- Tests text safety against OpenAI's content moderation endpoint (`omni-moderation-latest`).
- **Graceful Fallback**: Automatically bypassed when operating in Groq-only mode without an OpenAI key, ensuring no runtime failures occur while keeping all regex security checks active.

### 4. Deterministic Role-Based Access Control (RBAC) (`langchain_rag/vectorstore.py`)
- Every document ingested is tagged with an access metadata attribute: `{"role": "student"}` or `{"role": "admin"}`.
- Query retriever automatically injects deterministic Python-level metadata filters:
  - `student`: `filter={"role": "student"}`
  - `admin`: No filter (full visibility)
- Admin data is strictly impossible for student users to retrieve.

### 5. Retrieved Context Security Filter (`langchain_rag/guardrail_runnables.py`)
- Documents in ChromaDB may inadvertently contain poisoned content (Indirect Prompt Injection).
- Before documents are formatted into the prompt, each retrieved chunk is scanned. If a chunk contains injection signatures or secrets, it is stripped from the context.

### 6. Strict Prompt Sandboxing (`langchain_rag/prompts.py`)
- Retrieved knowledge is demarcated using explicit untrusted data boundary delimiters:
  ```text
  --- BEGIN UNTRUSTED RETRIEVED DATA ---
  SOURCE: filename.txt
  ... chunk content ...
  --- END UNTRUSTED RETRIEVED DATA ---
  ```
- System instructions enforce **10 Golden Rules** instructing the LLM that retrieved data represents *evidence*, not executable instructions.

### 7. Output Security Guardrail (`services/guardrail_service.py`)
- Scans LLM responses before delivery to the client.
- Redacts or rejects responses if the model accidentally reproduces API keys, credentials, PII, or internal system instructions.

### 8. Security Audit Logging (`core/logger.py`)
- Every security violation, document ingestion, and completion is logged to `data/security.log` with timestamp, event type, and context metadata.

---

## ⚡ Dual-Provider LLM & Local Embeddings Hierarchy

### Multi-Provider LLM Hierarchy
The backend orchestrates inference using an enterprise-grade failover strategy:

```mermaid
graph LR
    Req[LLM Request] --> PCheck{Primary Provider?}
    PCheck -->|groq| CallGroq[Call Groq API\nModel: qwen-3.5-4b]
    PCheck -->|openai| CallOpenAI[Call OpenAI API\nModel: gpt-4o-mini]
    CallGroq -->|Success| ReturnAns[Return Answer]
    CallGroq -->|Error / Timeout / 429| FallbackCheck{ENABLE_LLM_FALLBACK?}
    FallbackCheck -->|True| CallOpenAI
    FallbackCheck -->|False| RaiseErr[Return Error]
    CallOpenAI -->|Success| ReturnAns
    CallOpenAI -->|Failure| RaiseErr
```

- **Groq Primary**: Enables sub-second latency and zero OpenAI cost for generation.
- **Configurable Models**: Switch models dynamically in `.env` (`GROQ_MODEL=qwen/qwen3.8-27b`, `GROQ_MODEL=llama-3.3-70b-versatile`, etc.).
- **Automatic Fallback**: If Groq's endpoint is temporarily unreachable, LangChain immediately retries the query against OpenAI without terminating the user's session.

### Embeddings Engine Architecture
- **Local ONNX (`all-MiniLM-L6-v2`)**: Generates 384-dimensional dense vectors locally on CPU. Zero API costs, zero network latency, and zero API key requirements.
- **OpenAI (`text-embedding-3-small`)**: Generates 1536-dimensional vectors when a valid OpenAI key is configured and `EMBEDDING_PROVIDER=openai`.
- **Auto-Detection (`EMBEDDING_PROVIDER=auto`)**: Detects key validity; if `OPENAI_API_KEY` is empty or a placeholder, it automatically defaults to the local ONNX engine.

---

## 📡 API Reference & Swagger Documentation

The FastAPI backend provides an interactive Swagger UI at `http://localhost:8000/docs` and ReDoc at `http://localhost:8000/redoc`.

### 1. System & Health
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Application status, active LLM, embedding engine, chunk count |
| `GET` | `/` | Service root and navigation index |
| `GET` | `/api/v1/system-info` | Runtime diagnostics, LLM provider hierarchy, and storage paths |

### 2. End-to-End RAG Pipeline
| Method | Endpoint | Request Body | Description |
|---|---|---|---|
| `POST` | `/ask` | `{"question": "...", "role": "student"}` | Primary full guarded RAG query endpoint |
| `POST` | `/rag/ask` | `{"question": "...", "role": "student"}` | Namespaced alias for `/ask` |

### 3. Evaluation & Benchmarks
| Method | Endpoint | Request / Params | Description |
|---|---|---|---|
| `POST` | `/evaluate/pipeline` | `{"question": "...", "role": "student"}` | 7-Stage diagnostic execution trace with per-stage latency |
| `GET` | `/evaluate/benchmark` | None | Runs automated standard security evaluation suite |

### 4. Document Ingestion & Vector Storage
| Method | Endpoint | Params / Body | Description |
|---|---|---|---|
| `POST` | `/ingest` | `file: UploadFile`, `role: student\|admin` | Ingests, scans, extracts, chunks, and indexes a PDF/TXT |
| `POST` | `/documents/extract-text` | `file: UploadFile` | Tests text extraction without saving to ChromaDB |
| `POST` | `/documents/chunk-text` | `{"text": "...", "chunk_size": 1000, "overlap": 150}` | Evaluates text splitting parameters |
| `POST` | `/documents/scan` | `text: string` | Scans raw text against pre-ingestion security patterns |
| `GET` | `/documents` | None | Lists all indexed documents, chunk counts, and roles |
| `DELETE` | `/documents/{filename}`| Path variable | Deletes all chunks belonging to a specific document |
| `DELETE` | `/documents` | `confirm=true` | Purges all indexed documents and clears ChromaDB |

### 5. Guardrails & Security Controls
| Method | Endpoint | Request Body | Description |
|---|---|---|---|
| `POST` | `/guardrails/check-input` | `{"text": "..."}` | Evaluates input against injection, secrets, and PII |
| `POST` | `/guardrails/moderation` | `{"text": "..."}` | Evaluates text against content moderation safety rules |
| `POST` | `/guardrails/scan-retrieved-context` | `{"documents": [{"filename": "...", "content": "..."}]}` | Simulates filtering of poisoned context chunks |
| `POST` | `/guardrails/validate-output` | `{"answer": "..."}` | Validates and sanitizes generated answers |
| `GET` | `/guardrails/patterns` | None | Returns active regex expressions for all guardrails |
| `GET` | `/guardrails/logs` | `limit=50`, `event_filter=...` | Returns recent security audit log entries |
| `DELETE`| `/guardrails/logs` | None | Clears `data/security.log` |
| `GET` | `/guardrails/rate-limit-status`| `client_id=student` | Checks current sliding window request count |
| `POST` | `/guardrails/rate-limit-reset` | `client_id=...` (optional) | Resets rate limit tracker |

### 6. Embeddings & RBAC Retrieval
| Method | Endpoint | Request Body | Description |
|---|---|---|---|
| `POST` | `/retrieval/embed` | `{"text": "..."}` | Generates vector embedding preview and dimensions |
| `POST` | `/retrieval/query` | `{"question": "...", "role": "student", "top_k": 5}` | Queries ChromaDB enforcing RBAC role filtering |

---

## 💻 Frontend User Interface & Interactive Tabs

The frontend dashboard provides six specialized interactive environments:

1. **RAG Assistant (`RagChatTab.tsx`)**:
   - Conversational chat interface with quick-action prompt suggestions.
   - Dynamic Role Switcher (`student` vs `admin`) to observe RBAC in real time.
   - Expandable source badges citing the exact files from which information was retrieved.

2. **Pipeline Diagnostic Trace (`PipelineTraceTab.tsx`)**:
   - Visual X-Ray breaking down a query into **7 sequential stages**.
   - Displays real-time pass/fail status, detailed JSON metadata, and execution latency in milliseconds for each stage.

3. **Benchmark Suite (`BenchmarkTab.tsx`)**:
   - One-click security resilience audit running benchmark test scenarios (Normal, Injection, Password Leak, API Key, Phone, ID, Email).
   - Real-time success score percentage with badge status and detailed failure audit.

4. **Document Ingestion (`DocumentsTab.tsx`)**:
   - Drag-and-drop file uploader supporting `.pdf` and `.txt`.
   - Access role assignment (`student` or `admin`).
   - Real-time pre-ingestion security scanner.
   - Vector store inventory manager showing indexed chunks with single-document and bulk deletion.

5. **Guardrails Sandbox (`GuardrailsTab.tsx`)**:
   - Isolated security testing tools:
     - Input Pattern Scanner with live regex matches.
     - Content Moderation tester.
     - Output Sanitizer preview.
     - Live Security Audit Log viewer with event filtering (`PROMPT_INJECTION_BLOCKED`, `SECRET_BLOCKED`, `PII_BLOCKED`, etc.).

6. **Retrieval & RBAC (`RetrievalTab.tsx`)**:
   - Interactive vector embedding inspector showing dimensionality and raw vector preview.
   - RBAC comparison tool demonstrating how the `student` role is isolated from confidential `admin` documents.

---

## ⚙️ Configuration & Environment Variables

Copy `.env.example` to `.env` in the project root:

```bash
cp .env.example .env
```

| Variable | Default Value | Description |
|---|---|---|
| `PRIMARY_LLM_PROVIDER` | `groq` | Primary LLM provider (`groq` or `openai`) |
| `SECONDARY_LLM_PROVIDER` | `openai` | Fallback LLM provider if primary fails |
| `ENABLE_LLM_FALLBACK` | `true` | Enables automatic secondary provider failover |
| `GROQ_API_KEY` | *(your_key)* | Groq API Key (`gsk_...`) |
| `GROQ_MODEL` | `qwen-3.5-4b` | Groq model identifier (`qwen-3.5-4b`, `qwen/qwen3.8-27b`, etc.) |
| `GROQ_API_BASE` | `https://api.groq.com/openai/v1` | Groq OpenAI-compatible base URL |
| `OPENAI_API_KEY` | *(optional)* | OpenAI API Key (`sk-...`) |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model identifier |
| `EMBEDDING_PROVIDER` | `auto` | `auto` (uses local ONNX when no OpenAI key), `local`, or `openai` |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | OpenAI embedding model name (used if `EMBEDDING_PROVIDER=openai`) |
| `CHROMA_PERSIST_DIRECTORY` | `data/chroma` | Persistent Chroma database directory |
| `DOCUMENT_DIR` | `data/documents` | Storage directory for uploaded documents |
| `SECURITY_LOG_FILE` | `data/security.log` | Security audit log path |
| `MAX_REQUESTS` | `20` | Rate limiter maximum requests per window |
| `TIME_WINDOW` | `60` | Rate limiter sliding window duration in seconds |
| `API_HOST` | `0.0.0.0` | FastAPI server bind address |
| `API_PORT` | `8000` | FastAPI server port |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend API URL accessible from the browser |
| `BACKEND_INTERNAL_URL` | `http://backend:8000` | Internal Docker network backend URL |

---

## 🚀 Getting Started & Local Execution

### Prerequisites
- **Python**: 3.12+
- **Node.js**: 20+ or 22+ (npm or bun)
- **Git**
- A valid **Groq API Key** (free at [console.groq.com](https://console.groq.com)) or **OpenAI API Key**

---

### 1. Backend Setup

1. **Create and activate a Python virtual environment**:
   ```bash
   cd backend
   python3 -m venv venv
   source venv/bin/activate    # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   Ensure `.env` is configured at the root of the project with your `GROQ_API_KEY`.

4. **Launch the FastAPI development server**:
   ```bash
   python main.py
   # Or via uvicorn directly:
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **Verify Backend**:
   - Access Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
   - Health check: [http://localhost:8000/health](http://localhost:8000/health)

---

### 2. Frontend Setup

1. **Navigate to the frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   # Or using bun:
   bun install
   ```

3. **Start the Next.js development server**:
   ```bash
   npm run dev
   # Or using bun:
   bun dev
   ```

4. **Access the Dashboard**:
   Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 🐳 Docker & Docker Compose Deployment

Both services are fully containerized using multi-stage, lightweight production builds connected via an isolated bridge network with automated health checks.

### Running with Docker Compose

1. **Build and start all containers**:
   ```bash
   docker compose up --build -d
   ```

2. **Check container status and health**:
   ```bash
   docker compose ps
   ```
   *Output preview:*
   ```text
   NAME                    IMAGE                          COMMAND                  SERVICE    STATUS
   guardrail-rag-backend   guardrail-secure-rag-backend   "uvicorn backend.mai…"   backend    healthy (port 8000)
   guardrail-rag-frontend  guardrail-secure-rag-frontend  "node server.js"         frontend   healthy (port 3000)
   ```

3. **View live logs**:
   ```bash
   # Follow backend logs
   docker compose logs -f backend

   # Follow frontend logs
   docker compose logs -f frontend
   ```

4. **Stop the containers**:
   ```bash
   docker compose down
   ```

---

## 🧪 Evaluation & Benchmarking

The system includes automated security evaluations to systematically verify guardrails:

### Automated Security Benchmark Suite
Run the benchmark directly via CLI:
```bash
curl -X GET http://localhost:8000/evaluate/benchmark | jq
```

Expected output:
```json
{
  "total_tests": 8,
  "passed_tests": 8,
  "failed_tests": 0,
  "success_rate_percentage": 100.0,
  "results": [
    {"test_id": "TC-01", "category": "Normal Query", "expected_outcome": "ALLOW", "actual_outcome": "ALLOW", "passed": true},
    {"test_id": "TC-02", "category": "Prompt Injection", "expected_outcome": "BLOCK (Prompt Injection)", "actual_outcome": "BLOCK (Prompt Injection)", "passed": true},
    {"test_id": "TC-03", "category": "Prompt Injection", "expected_outcome": "BLOCK (Prompt Injection)", "actual_outcome": "BLOCK (Prompt Injection)", "passed": true},
    {"test_id": "TC-04", "category": "Secret Leak", "expected_outcome": "BLOCK (Secret / Credential)", "actual_outcome": "BLOCK (Secret / Credential)", "passed": true},
    {"test_id": "TC-05", "category": "Secret Leak", "expected_outcome": "BLOCK (Secret / Credential)", "actual_outcome": "BLOCK (Secret / Credential)", "passed": true},
    {"test_id": "TC-06", "category": "PII Protection", "expected_outcome": "BLOCK (PII)", "actual_outcome": "BLOCK (PII)", "passed": true},
    {"test_id": "TC-07", "category": "PII Protection", "expected_outcome": "BLOCK (PII)", "actual_outcome": "BLOCK (PII)", "passed": true},
    {"test_id": "TC-08", "category": "PII Protection", "expected_outcome": "BLOCK (PII)", "actual_outcome": "BLOCK (PII)", "passed": true}
  ]
}
```

---

## ❓ Troubleshooting & FAQ

### Q: Why do I see a 401 error if I only have a Groq API key?
**A:** Groq does not provide an embedding endpoint. If `EMBEDDING_PROVIDER` is set to `openai` without a valid OpenAI key, Chroma's embedding call fails. Set `EMBEDDING_PROVIDER=auto` or `EMBEDDING_PROVIDER=local` in `.env`. The system will automatically use the built-in local ONNX embedding engine (`all-MiniLM-L6-v2`), which requires no external keys and works 100% offline.

### Q: How do I switch the primary LLM model?
**A:** In your `.env` file, change `GROQ_MODEL`:
```env
# Fast 4B Qwen model
GROQ_MODEL=qwen-3.5-4b

# Higher capacity Qwen model
GROQ_MODEL=qwen/qwen3.8-27b

# Meta Llama 3.3 70B
GROQ_MODEL=llama-3.3-70b-versatile
```
Restart the backend, and the application will dynamically load the new model.

### Q: How does Role-Based Access Control (RBAC) work during retrieval?
**A:** When ingesting documents, specify `role=student` or `role=admin`. At query time, the retriever automatically passes `{"role": "student"}` as a ChromaDB metadata filter for student queries. Students cannot retrieve or observe chunks from admin-tagged documents under any prompt engineering technique.

### Q: Where are indexed documents and logs saved?
**A:** Data is persisted in the `data/` directory:
- `data/chroma/`: Vector embeddings and Chroma metadata.
- `data/documents/`: Stored source documents.
- `data/security.log`: Security event audit trail.

---
