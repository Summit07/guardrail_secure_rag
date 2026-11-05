from fastapi import APIRouter, HTTPException
from config import EMBEDDING_MODEL
from services.vector_service import create_embedding
from services.retrieval_service import retrieve_documents
from models.retrieval import (
    EmbedRequest,
    EmbedResponse,
    RetrievalQueryRequest,
    RetrievalQueryResponse,
    RetrievedChunk
)

router = APIRouter(prefix="/retrieval", tags=["Embeddings & Retrieval (RBAC)"])


@router.post(
    "/embed",
    response_model=EmbedResponse,
    summary="Generate Vector Embedding",
    description="Computes embedding vector for input text using OpenAI embedding model."
)
def compute_embedding(request: EmbedRequest):
    embedding = create_embedding(request.text)
    return {
        "model": EMBEDDING_MODEL,
        "dimension": len(embedding),
        "embedding_preview": embedding[:5]
    }


@router.post(
    "/query",
    response_model=RetrievalQueryResponse,
    summary="Query Knowledge Base with Role-Based Access Control (RBAC)",
    description="""
Retrieves matching chunks from ChromaDB enforcing access control:
- **Role 'student'**: can ONLY see student-classified documents.
- **Role 'admin'**: has full visibility across student and admin documents.

*Note: Access control is enforced deterministically in Python code before LLM inference.*
"""
)
def query_retrieval(request: RetrievalQueryRequest):
    role = request.role.lower().strip()
    if role not in ["student", "admin"]:
        raise HTTPException(status_code=400, detail="Role must be student or admin.")

    documents, metadatas = retrieve_documents(
        question=request.question,
        role=role,
        top_k=request.top_k
    )

    chunks = []
    for idx, (doc, meta) in enumerate(zip(documents, metadatas)):
        chunks.append(RetrievedChunk(
            chunk_index=idx,
            content=doc,
            metadata=meta,
            source_filename=meta.get("filename", "unknown"),
            role_access=meta.get("role", "student")
        ))

    return RetrievalQueryResponse(
        query=request.question,
        role=role,
        top_k=request.top_k,
        retrieved_count=len(chunks),
        chunks=chunks
    )

