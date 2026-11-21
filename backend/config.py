import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file at the project root
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=ROOT_DIR / ".env")

# Also check backend/.env if present
if (ROOT_DIR / "backend" / ".env").exists():
    load_dotenv(dotenv_path=ROOT_DIR / "backend" / ".env")

# ============================================================
# HELPER FUNCTIONS FOR VALIDATING API KEYS
# ============================================================
def is_valid_openai_key(key: Optional[str]) -> bool:
    if not key:
        return False
    k = key.strip()
    return bool(
        k.startswith("sk-")
        and not k.startswith("sk-placeholder")
        and not k.startswith("your_openai")
        and len(k) >= 20
    )


def is_valid_groq_key(key: Optional[str]) -> bool:
    if not key:
        return False
    k = key.strip()
    return bool(
        (k.startswith("gsk_") or len(k) >= 20)
        and not k.startswith("gsk-placeholder")
        and not k.startswith("your_groq")
    )


def get_embedding_provider() -> str:
    """
    Determines active embedding provider:
    - 'local': Uses local ONNX all-MiniLM-L6-v2 (Zero API keys needed, works offline).
    - 'openai': Uses OpenAI embeddings (requires valid OPENAI_API_KEY).
    - 'auto': Automatically selects 'openai' only if a valid sk- key is set; otherwise defaults to 'local'.
    """
    prov = os.getenv("EMBEDDING_PROVIDER", "auto").lower().strip()
    if prov in ("local", "onnx", "chroma"):
        return "local"
    if prov == "openai":
        return "openai"
    # Auto detection:
    openai_k = os.getenv("OPENAI_API_KEY", "")
    if is_valid_openai_key(openai_k):
        return "openai"
    return "local"


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================
APP_NAME = "Secure RAG with Guardrails"
APP_DESCRIPTION = """
## Secure RAG Application & Guardrails Evaluation System (LangChain Workflow)

This application provides a production-grade, systematic implementation of a 
modern **Retrieval-Augmented Generation (RAG)** pipeline powered by **LangChain Expression Language (LCEL)** 
and protected by multi-layered security guardrails.

### Modern LangChain & Guardrails Architecture
1. **Multi-Provider LLM Integration**:
   - **Primary**: Groq API (High-performance inference with Qwen-3.5 4B parameter model).
   - **Secondary / Fallback**: OpenAI API (e.g. gpt-4o-mini).
2. **Zero-API-Key Local Embeddings**: Built-in offline ONNX embeddings (`all-MiniLM-L6-v2`) active when OpenAI key is not configured.
3. **Configurable Models**: Switch models dynamically via environment variables (`GROQ_MODEL`, `OPENAI_MODEL`, `LLM_MODEL`).
4. **LangChain Document Loaders & Splitters**: `PyPDFLoader`, `TextLoader`, and `RecursiveCharacterTextSplitter`.
5. **LangChain VectorStore & Embeddings**: `langchain_chroma.Chroma` with local ONNX or OpenAI embeddings.
6. **LangChain LCEL RAG Chains**: Declarative sequences with `RunnablePassthrough`, `RunnableLambda`, and `StrOutputParser`.
7. **Custom LangChain Guardrail Runnables**:
   - `InputSecurityRunnable`: Rate limiting, regex scanning (Injections, Secrets, PII), and Content Moderation.
   - `RetrievedContextSecurityRunnable`: Filters malicious chunks before context formatting.
   - `OutputSecurityRunnable`: Sanitizes and validates LLM answers against leakage.
8. **Deterministic Python RBAC**: Role-based access control (`student` vs. `admin`) applied at the retriever layer.
9. **Step-by-Step Diagnostic Trace**: Full pipeline evaluation measuring latency (ms) and safety per stage.
10. **Automated Benchmark Suite**: Standard evaluation scenarios verifying guardrail resilience.
"""
APP_VERSION = "1.0.0"

# ============================================================
# LLM PROVIDERS CONFIGURATION (Groq Primary, OpenAI Secondary)
# ============================================================

# Groq (Primary LLM Provider)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen-3.5-4b")
GROQ_API_BASE = os.getenv("GROQ_API_BASE", "https://api.groq.com/openai/v1")

# OpenAI (Secondary / Fallback LLM Provider)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", os.getenv("LLM_MODEL", "gpt-4o-mini"))

# LLM Provider Hierarchy Configuration
_configured_primary = os.getenv("PRIMARY_LLM_PROVIDER", "").lower().strip()
if _configured_primary in ("groq", "openai"):
    PRIMARY_LLM_PROVIDER = _configured_primary
else:
    PRIMARY_LLM_PROVIDER = "groq" if is_valid_groq_key(GROQ_API_KEY) else "openai"

_default_secondary = "openai" if PRIMARY_LLM_PROVIDER == "groq" else "groq"
SECONDARY_LLM_PROVIDER = os.getenv("SECONDARY_LLM_PROVIDER") or os.getenv("FALLBACK_LLM_PROVIDER") or _default_secondary
ENABLE_LLM_FALLBACK = os.getenv("ENABLE_LLM_FALLBACK", "true").lower() in ("true", "1", "yes")

# Active LLM Model (prioritizes Groq model if Groq key exists, else OpenAI)
LLM_MODEL = os.getenv("LLM_MODEL") or (GROQ_MODEL if is_valid_groq_key(GROQ_API_KEY) else OPENAI_MODEL)

# Embeddings Engine Configuration
EMBEDDING_PROVIDER = get_embedding_provider()
if EMBEDDING_PROVIDER == "local":
    EMBEDDING_MODEL = os.getenv("LOCAL_EMBEDDING_MODEL", "all-MiniLM-L6-v2")
else:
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
    if not is_valid_openai_key(api_key):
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
