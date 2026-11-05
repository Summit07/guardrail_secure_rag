import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file at the project root
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=ROOT_DIR / ".env")

# ============================================================
# APPLICATION CONFIGURATION
# ============================================================
APP_NAME = "Secure RAG with Guardrails"
APP_DESCRIPTION = """
## Secure RAG Application & Guardrails Evaluation System

This application provides a production-grade, systematic implementation of a 
**Retrieval-Augmented Generation (RAG)** pipeline protected by multi-layered 
security guardrails.

### RAG Pipeline & Guardrails Architecture
1. **Rate Limiting**: Throttles incoming client requests to prevent abuse and DoS.
2. **Input Guardrail**: Scans queries for Prompt Injections, Leaked Secrets, and PII.
3. **Content Safety Moderation**: Automated OpenAI moderation check.
4. **Document Ingestion Security**: Pre-ingestion scanning of PDF/TXT documents before vectorization.
5. **Role-Based Access Control (RBAC)**: Enforces document segregation between `student` and `admin` roles in Python code.
6. **Retrieved Context Guardrail**: Scans retrieved chunks for indirect prompt injections and stored secrets.
7. **Safe Prompt Construction**: Encapsulates retrieved knowledge inside untrusted delimiters with strict security instructions.
8. **Output Guardrail**: Inspects LLM answers for credential leakage, PII exposure, and system prompt disclosure.
9. **Security Audit Logging**: Comprehensive timestamped logging of all security events and violations.
10. **Evaluation & Tracing**: Step-by-step pipeline tracing and evaluation benchmark suite.
"""
APP_VERSION = "1.0.0"

# OpenAI Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-5")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# Storage & Directory Paths
BASE_DIR = ROOT_DIR
DATA_DIR = BASE_DIR / "data"
DOCUMENT_DIR = DATA_DIR / "documents"
CHROMA_DIR = DATA_DIR / "chroma"
LOG_FILE = DATA_DIR / "security.log"

# Rate Limiting Configuration
MAX_REQUESTS = int(os.getenv("MAX_REQUESTS", "20"))
TIME_WINDOW = int(os.getenv("TIME_WINDOW", "60"))

# Create necessary directories
DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)


def get_openai_client() -> OpenAI:
    """
    Returns an initialized OpenAI client.
    Raises RuntimeError if OPENAI_API_KEY is not set when called.
    """
    api_key = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY environment variable is not set. "
            "Please create a .env file with OPENAI_API_KEY=your_key."
        )
    return OpenAI(api_key=api_key)


class LazyOpenAIClient:
    """
    A wrapper around OpenAI client that initializes lazily when accessed.
    This allows FastAPI and Swagger UI to start cleanly even if the API key
    is not yet populated in .env.
    """
    def __init__(self):
        self._client: Optional[OpenAI] = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            self._client = get_openai_client()
        return self._client

    def __getattr__(self, name):
        return getattr(self.client, name)


# Exported client instance compatible with original main.py usage
client = LazyOpenAIClient()

