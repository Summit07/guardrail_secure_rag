from typing import List, Dict, Any, Optional
from pathlib import Path
import chromadb
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStoreRetriever
from fastapi import HTTPException
from config import CHROMA_DIR, get_embedding_provider
from langchain_rag.embeddings import get_langchain_embeddings

COLLECTION_NAME = "secure_rag_documents"

_vectorstore_instance: Optional[Chroma] = None
_cached_provider: Optional[str] = None


def get_langchain_vectorstore() -> Chroma:
    """
    Returns a persistent LangChain Chroma VectorStore instance.
    Automatically handles dimension shifts if provider switches between local (384) and openai (1536).
    """
    global _vectorstore_instance, _cached_provider
    provider = get_embedding_provider()
    embeddings = get_langchain_embeddings()

    if _vectorstore_instance is None or _cached_provider != provider:
        _cached_provider = provider
        try:
            _vectorstore_instance = Chroma(
                collection_name=COLLECTION_NAME,
                persist_directory=str(CHROMA_DIR),
                embedding_function=embeddings
            )
            # Verify collection integrity
            _ = _vectorstore_instance._collection.count()
        except Exception as e:
            if "dimension" in str(e).lower() or "expect" in str(e).lower():
                client = chromadb.PersistentClient(path=str(CHROMA_DIR))
                try:
                    client.delete_collection(COLLECTION_NAME)
                except Exception:
                    pass
                _vectorstore_instance = Chroma(
                    collection_name=COLLECTION_NAME,
                    persist_directory=str(CHROMA_DIR),
                    embedding_function=embeddings
                )
            else:
                raise e

    return _vectorstore_instance


def add_documents_to_vectorstore(documents: List[Document]) -> List[str]:
    """
    Adds LangChain Document objects to the Chroma vector store.
    """
    if not documents:
        return []
    vectorstore = get_langchain_vectorstore()
    ids = [doc.metadata.get("chunk_id") for doc in documents if doc.metadata.get("chunk_id")]
    if ids and len(ids) == len(documents):
        return vectorstore.add_documents(documents=documents, ids=ids)
    return vectorstore.add_documents(documents=documents)


def get_rbac_retriever(role: str, top_k: int = 5) -> VectorStoreRetriever:
    """
    Returns a LangChain VectorStoreRetriever with deterministic Python-level
    Role-Based Access Control (RBAC) metadata filtering.
    """
    vectorstore = get_langchain_vectorstore()
    if role == "admin":
        return vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={"k": top_k}
        )
    else:
        return vectorstore.as_retriever(
            search_type="similarity",
            search_kwargs={
                "k": top_k,
                "filter": {"role": "student"}
            }
        )


def get_collection_count() -> int:
    """
    Returns total number of chunks indexed in the Chroma collection.
    """
    try:
        vectorstore = get_langchain_vectorstore()
        return vectorstore._collection.count()
    except Exception:
        return 0


def list_indexed_documents() -> Dict[str, Any]:
    """
    Summarizes all indexed documents in the LangChain vector store.
    """
    vectorstore = get_langchain_vectorstore()
    try:
        results = vectorstore._collection.get(include=["metadatas"])
        metadatas = results.get("metadatas") or []
    except Exception:
        metadatas = []

    doc_summary: Dict[str, Dict[str, Any]] = {}
    for meta in metadatas:
        fname = meta.get("filename", "unknown")
        role = meta.get("role", "student")
        if fname not in doc_summary:
            doc_summary[fname] = {"filename": fname, "roles": set(), "chunk_count": 0}
        doc_summary[fname]["roles"].add(role)
        doc_summary[fname]["chunk_count"] += 1

    formatted_docs = [
        {
            "filename": info["filename"],
            "roles": sorted(list(info["roles"])),
            "chunk_count": info["chunk_count"]
        }
        for info in doc_summary.values()
    ]

    return {
        "total_chunks": get_collection_count(),
        "unique_documents_count": len(formatted_docs),
        "documents": formatted_docs
    }


def delete_document_by_filename(filename: str) -> int:
    """
    Deletes all chunks belonging to a document filename from Chroma.
    """
    vectorstore = get_langchain_vectorstore()
    try:
        existing = vectorstore._collection.get(
            where={"filename": filename},
            include=["metadatas"]
        )
        ids_to_delete = existing.get("ids", [])
        if ids_to_delete:
            vectorstore._collection.delete(ids=ids_to_delete)
        return len(ids_to_delete)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete document from Chroma: {str(e)}"
        )


def clear_all_documents() -> int:
    """
    Purges all documents from the LangChain vector store.
    """
    global _vectorstore_instance
    vectorstore = get_langchain_vectorstore()
    count = get_collection_count()
    try:
        vectorstore.delete_collection()
        _vectorstore_instance = None
        get_langchain_vectorstore()
        return count
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reset Chroma vector store: {str(e)}"
        )
