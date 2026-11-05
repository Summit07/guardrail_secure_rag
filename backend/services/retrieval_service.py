from typing import Tuple, List, Dict, Any
from services.vector_service import collection, create_embedding


# ============================================================
# RETRIEVAL (ROLE-BASED ACCESS CONTROL)
# ============================================================
def retrieve_documents(
    question: str,
    role: str,
    top_k: int = 5
) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Retrieves matching document chunks from ChromaDB.

    ACCESS CONTROL:
    - Student can only retrieve student documents.
    - Admin can retrieve all documents.

    IMPORTANT:
    This authorization happens in Python.
    We do NOT ask the LLM to decide access.
    Preserves exact logic from original main.py.
    """
    query_embedding = create_embedding(question)

    if role == "admin":
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
    else:
        result = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={
                "role": "student"
            }
        )

    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]

    return documents, metadatas

