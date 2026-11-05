import hashlib
from typing import List, Dict, Any, Tuple
import chromadb
from fastapi import HTTPException
from config import CHROMA_DIR, EMBEDDING_MODEL, client

# ============================================================
# CHROMADB PERSISTENT CLIENT & COLLECTION
# ============================================================
chroma_client = chromadb.PersistentClient(path=str(CHROMA_DIR))
collection = chroma_client.get_or_create_collection(name="secure_rag_documents")


# ============================================================
# EMBEDDING GENERATION
# ============================================================
def create_embedding(text: str) -> List[float]:
    """
    Generates embedding vectors using OpenAI Embedding Model.
    Preserves original implementation logic.
    """
    try:
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"OpenAI embedding generation failed: {str(e)}"
        )


def add_document_chunks(
    filename: str,
    role: str,
    chunks: List[str]
) -> int:
    """
    Embeds and stores document chunks in ChromaDB with metadata.
    """
    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[Dict[str, str]] = []
    embeddings: List[List[float]] = []

    for index, chunk in enumerate(chunks):
        chunk_id = hashlib.sha256(
            f"{filename}-{index}-{chunk}".encode("utf-8")
        ).hexdigest()

        embedding = create_embedding(chunk)

        ids.append(chunk_id)
        documents.append(chunk)
        metadatas.append({
            "filename": filename,
            "role": role,
            "chunk_index": str(index)
        })
        embeddings.append(embedding)

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings
    )
    return len(chunks)


def list_indexed_documents() -> Dict[str, Any]:
    """
    Summarizes all indexed documents in the vector store.
    """
    results = collection.get(include=["metadatas"])
    metadatas = results.get("metadatas") or []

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
        "total_chunks": collection.count(),
        "unique_documents_count": len(formatted_docs),
        "documents": formatted_docs
    }


def delete_document_by_filename(filename: str) -> int:
    """
    Deletes all chunks belonging to a document from ChromaDB.
    """
    # Fetch chunk IDs with this filename
    existing = collection.get(
        where={"filename": filename},
        include=["metadatas"]
    )
    ids_to_delete = existing.get("ids", [])
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)
    return len(ids_to_delete)


def clear_all_documents() -> int:
    """
    Clears all documents and resets the ChromaDB collection.
    """
    global collection
    count = collection.count()
    chroma_client.delete_collection("secure_rag_documents")
    collection = chroma_client.get_or_create_collection(name="secure_rag_documents")
    return count
