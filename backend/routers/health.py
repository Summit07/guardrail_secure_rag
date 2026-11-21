from fastapi import APIRouter
import os
from config import (
    APP_NAME,
    GROQ_API_KEY,
    GROQ_MODEL,
    GROQ_API_BASE,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    LLM_MODEL,
    EMBEDDING_MODEL,
    CHROMA_DIR,
    DOCUMENT_DIR,
    LOG_FILE,
    is_valid_groq_key,
    is_valid_openai_key,
    get_embedding_provider
)
from services.vector_service import collection

router = APIRouter(tags=["System & Health"])


@router.get(
    "/health",
    summary="Application Health Check",
    description="Returns the health status, application name, primary LLM provider, embedding provider, and count of indexed document chunks."
)
def health():
    """
    Health check endpoint returning application status, active LLM provider, embedding engine, and indexed chunk count.
    """
    groq_k = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    has_groq = is_valid_groq_key(groq_k)
    groq_m = os.getenv("GROQ_MODEL") or GROQ_MODEL or "qwen-3.5-4b"
    openai_m = os.getenv("OPENAI_MODEL") or OPENAI_MODEL or "gpt-4o-mini"
    emb_prov = get_embedding_provider()

    return {
        "status": "running",
        "application": APP_NAME,
        "primary_llm_provider": "groq" if has_groq else "openai",
        "active_model": groq_m if has_groq else openai_m,
        "embedding_provider": emb_prov,
        "embedding_model": "all-MiniLM-L6-v2 (local ONNX)" if emb_prov == "local" else (os.getenv("EMBEDDING_MODEL") or "text-embedding-3-small"),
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
    description="Provides runtime configuration, LLM provider hierarchy (Groq primary, OpenAI secondary), and storage paths."
)
def system_info():
    groq_k = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    openai_k = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
    has_groq = is_valid_groq_key(groq_k)
    has_openai = is_valid_openai_key(openai_k)
    groq_m = os.getenv("GROQ_MODEL") or GROQ_MODEL or "qwen-3.5-4b"
    openai_m = os.getenv("OPENAI_MODEL") or OPENAI_MODEL or "gpt-4o-mini"
    emb_prov = get_embedding_provider()

    return {
        "application": APP_NAME,
        "llm_hierarchy": {
            "primary": {
                "provider": "groq",
                "configured": has_groq,
                "model": groq_m,
                "endpoint": os.getenv("GROQ_API_BASE") or GROQ_API_BASE
            },
            "secondary": {
                "provider": "openai",
                "configured": has_openai,
                "model": openai_m
            }
        },
        "active_llm_model": groq_m if has_groq else openai_m,
        "embedding_engine": {
            "provider": emb_prov,
            "model": "all-MiniLM-L6-v2" if emb_prov == "local" else (os.getenv("EMBEDDING_MODEL") or "text-embedding-3-small"),
            "offline": emb_prov == "local"
        },
        "documents_indexed_count": collection.count(),
        "paths": {
            "chroma_dir": str(CHROMA_DIR),
            "document_dir": str(DOCUMENT_DIR),
            "log_file": str(LOG_FILE)
        }
    }
