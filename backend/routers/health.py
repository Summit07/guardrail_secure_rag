from fastapi import APIRouter
from config import APP_NAME, LLM_MODEL, EMBEDDING_MODEL, CHROMA_DIR, DOCUMENT_DIR, LOG_FILE
from services.vector_service import collection

router = APIRouter(tags=["System & Health"])


@router.get(
    "/health",
    summary="Application Health Check",
    description="Returns the health status, application name, and current count of indexed document chunks."
)
def health():
    """
    Health check endpoint returning application status and indexed chunk count.
    Preserves exact response format from original main.py.
    """
    return {
        "status": "running",
        "application": APP_NAME,
        "documents": collection.count()
    }


@router.get(
    "/",
    summary="Root Navigation Index",
    description="Returns service metadata and direct navigation links for Swagger docs and key endpoints."
)
def root():
    """
    Root endpoint returning service status and route links.
    Preserves exact response format from original main.py.
    """
    return {
        "message": "Secure RAG application is running.",
        "docs": "/docs",
        "health": "/health",
        "ingest": "/ingest",
        "ask": "/ask"
    }


@router.get(
    "/api/v1/system-info",
    summary="System Configuration & Diagnostics",
    description="Provides runtime configuration, model settings, and storage paths."
)
def system_info():
    return {
        "application": APP_NAME,
        "llm_model": LLM_MODEL,
        "embedding_model": EMBEDDING_MODEL,
        "documents_indexed_count": collection.count(),
        "paths": {
            "chroma_dir": str(CHROMA_DIR),
            "document_dir": str(DOCUMENT_DIR),
            "log_file": str(LOG_FILE)
        }
    }

