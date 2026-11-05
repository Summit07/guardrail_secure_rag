import sys
from pathlib import Path

# Ensure backend directory and root directory are in sys.path
BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
for _p in (str(BACKEND_DIR), str(ROOT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import (
    APP_NAME,
    APP_DESCRIPTION,
    APP_VERSION,
    OPENAI_API_KEY,
    LLM_MODEL,
    EMBEDDING_MODEL,
    DOCUMENT_DIR,
    CHROMA_DIR,
    LOG_FILE,
    client
)
from services.vector_service import collection, chroma_client
from core.rate_limiter import rate_limit, request_tracker
from core.logger import security_log
from services.document_service import extract_text, chunk_text
from core.security_patterns import (
    PROMPT_INJECTION_PATTERNS,
    SECRET_PATTERNS,
    PII_PATTERNS,
    scan_patterns
)
from services.guardrail_service import (
    check_input_security,
    scan_document,
    moderation_check,
    secure_retrieved_context,
    validate_output
)
from services.vector_service import create_embedding
from services.retrieval_service import retrieve_documents
from models.rag import AskRequest

# Import routers
from routers import health, rag, documents, guardrails, retrieval, evaluation

# ============================================================
# FASTAPI APPLICATION INITIALIZATION
# ============================================================
openapi_tags = [
    {
        "name": "System & Health",
        "description": "Core health checks, status verification, and root index navigation."
    },
    {
        "name": "RAG Pipeline (End-to-End)",
        "description": "Primary `/ask` and `/rag/ask` endpoints running the full guarded RAG cycle."
    },
    {
        "name": "Evaluation & Benchmarks",
        "description": "Step-by-step diagnostic tracing (`/evaluate/pipeline`) and automated guardrail benchmark suite (`/evaluate/benchmark`)."
    },
    {
        "name": "Document Ingestion & Management",
        "description": "Document ingestion (`/ingest`), extraction preview, text chunking, pre-ingestion security scan, and vector store management."
    },
    {
        "name": "Guardrails & Security Controls",
        "description": "Modular endpoints for independently testing and inspecting Input Guardrails, Content Moderation, Context Security, Output Guardrails, and Security Logs."
    },
    {
        "name": "Embeddings & Retrieval (RBAC)",
        "description": "Generate vector embeddings and test Role-Based Access Control (`student` vs `admin`) retrieval queries."
    }
]

app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    openapi_tags=openapi_tags,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for flexible integration and UI testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Modular Routers
app.include_router(health.router)
app.include_router(rag.router)
app.include_router(evaluation.router)
app.include_router(documents.router)
app.include_router(guardrails.router)
app.include_router(retrieval.router)


# ============================================================
# CLI ENTRY POINT
# ============================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

