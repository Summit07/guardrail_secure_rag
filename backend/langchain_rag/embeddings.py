from typing import Optional, List
import os
from langchain_core.embeddings import Embeddings
from langchain_openai import OpenAIEmbeddings
from config import (
    OPENAI_API_KEY,
    EMBEDDING_MODEL,
    get_embedding_provider,
    is_valid_openai_key
)


class LocalDefaultEmbeddings(Embeddings):
    """
    Local offline embedding model using Chroma's built-in ONNX all-MiniLM-L6-v2.
    Runs 100% locally on CPU with zero external API calls and requires no OpenAI API key.
    """
    def __init__(self):
        import chromadb.utils.embedding_functions as ef
        self._ef = ef.DefaultEmbeddingFunction()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        embeddings = self._ef(texts)
        return [list(map(float, v)) for v in embeddings]

    def embed_query(self, text: str) -> List[float]:
        embeddings = self._ef([text])
        return list(map(float, embeddings[0]))


_embeddings_instance: Optional[Embeddings] = None
_cached_provider: Optional[str] = None


def get_langchain_embeddings() -> Embeddings:
    """
    Returns a configured LangChain Embeddings instance:
    - If valid OPENAI_API_KEY is configured (and EMBEDDING_PROVIDER != 'local'), returns OpenAIEmbeddings.
    - Otherwise (default when running with Groq or offline), returns LocalDefaultEmbeddings (all-MiniLM-L6-v2).
    """
    global _embeddings_instance, _cached_provider
    provider = get_embedding_provider()

    if _embeddings_instance is None or _cached_provider != provider:
        _cached_provider = provider
        if provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
            _embeddings_instance = OpenAIEmbeddings(
                model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
                openai_api_key=api_key
            )
        else:
            _embeddings_instance = LocalDefaultEmbeddings()

    return _embeddings_instance


def compute_langchain_embedding(text: str) -> List[float]:
    """
    Computes embedding vector using the active embeddings engine.
    """
    embeddings = get_langchain_embeddings()
    return embeddings.embed_query(text)
