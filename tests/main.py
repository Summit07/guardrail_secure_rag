"""
Root application entrypoint delegating to backend.main while preserving full backward compatibility.
All original symbols, functions, endpoints, and variables remain directly importable from this module.
"""
import os
import re
import sys
import time
import hashlib
from pathlib import Path
from typing import Optional

# Ensure backend directory and root directory are in sys.path
CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parent
BACKEND_DIR = ROOT_DIR / "backend"

for _p in (str(BACKEND_DIR), str(ROOT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Configuration & Clients
from config import (
    APP_NAME,
    OPENAI_API_KEY,
    LLM_MODEL,
    EMBEDDING_MODEL,
    BASE_DIR,
    DATA_DIR,
    DOCUMENT_DIR,
    CHROMA_DIR,
    LOG_FILE,
    client
)

# ChromaDB & Vector Store
from services.vector_service import (
    chroma_client,
    collection,
    create_embedding
)

# Request Models
from models.rag import AskRequest

# Rate Limiter
from core.rate_limiter import (
    request_tracker,
    MAX_REQUESTS,
    TIME_WINDOW,
    rate_limit
)

# Logging
from core.logger import security_log

# Document Processing
from services.document_service import (
    extract_text,
    chunk_text
)

# Security Patterns & Scanner
from core.security_patterns import (
    PROMPT_INJECTION_PATTERNS,
    SECRET_PATTERNS,
    PII_PATTERNS,
    scan_patterns
)

# Guardrails
from services.guardrail_service import (
    check_input_security,
    scan_document,
    moderation_check,
    secure_retrieved_context,
    validate_output
)

# Retrieval
from services.retrieval_service import retrieve_documents

# Primary Router Functions
from routers.documents import ingest_document
from routers.rag import ask_question
from routers.health import health, root

# FastAPI Main Application
from backend.main import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
