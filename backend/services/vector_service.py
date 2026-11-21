from typing import List, Dict, Any
import hashlib
from langchain_core.documents import Document
from langchain_rag.embeddings import compute_langchain_embedding
from langchain_rag.vectorstore import (
    get_langchain_vectorstore,
    add_documents_to_vectorstore,
    list_indexed_documents as lc_list_documents,
    delete_document_by_filename as lc_delete_document,
    clear_all_documents as lc_clear_documents,
    get_collection_count
)

# Exposed for backward compatibility with root health check
class _CollectionProxy:
    """Proxy object preserving collection.count() interface."""
    def count(self) -> int:
        return get_collection_count()

collection = _CollectionProxy()
chroma_client = None  # Managed internally by LangChain Chroma


def create_embedding(text: str) -> List[float]:
    """
    Computes embedding using LangChain OpenAIEmbeddings.
    """
    return compute_langchain_embedding(text)


def add_document_chunks(
    filename: str,
    role: str,
    chunks: List[str]
) -> int:
    """
    Converts text chunks into LangChain Document objects and adds them
    to the LangChain Chroma vector store.
    """
    documents: List[Document] = []
    for index, chunk in enumerate(chunks):
        chunk_id = hashlib.sha256(
            f"{filename}-{index}-{chunk}".encode("utf-8")
        ).hexdigest()
        doc = Document(
            page_content=chunk,
            metadata={
                "filename": filename,
                "role": role,
                "chunk_index": str(index),
                "chunk_id": chunk_id
            }
        )
        documents.append(doc)

    add_documents_to_vectorstore(documents)
    return len(chunks)


def list_indexed_documents() -> Dict[str, Any]:
    """
    Lists indexed documents from the LangChain vector store.
    """
    return lc_list_documents()


def delete_document_by_filename(filename: str) -> int:
    """
    Deletes document chunks using LangChain vector store methods.
    """
    return lc_delete_document(filename)


def clear_all_documents() -> int:
    """
    Purges all documents from the LangChain vector store.
    """
    return lc_clear_documents()
