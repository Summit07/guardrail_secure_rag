from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class EmbedRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        description="Text content to calculate vector embeddings for.",
        example="Retrieval-Augmented Generation enhances LLM answers with verified data."
    )


class EmbedResponse(BaseModel):
    model: str
    dimension: int
    embedding_preview: List[float] = Field(
        ...,
        description="First 5 dimensions of the embedding vector."
    )


class RetrievalQueryRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        description="Search query to retrieve similar chunks for.",
        example="What is Python commonly used for?"
    )
    role: str = Field(
        default="student",
        description="User role enforcing RBAC ('student' or 'admin').",
        example="student"
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of top chunks to retrieve."
    )


class RetrievedChunk(BaseModel):
    chunk_index: int
    content: str
    metadata: Dict[str, Any]
    source_filename: str
    role_access: str


class RetrievalQueryResponse(BaseModel):
    query: str
    role: str
    top_k: int
    retrieved_count: int
    chunks: List[RetrievedChunk]

