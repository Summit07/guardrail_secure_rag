from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class IngestResponse(BaseModel):
    message: str = Field(..., example="Document ingested successfully.")
    filename: str = Field(..., example="python_security.txt")
    role: str = Field(..., example="student")
    chunks: int = Field(..., example=5)


class ChunkRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        description="Raw text content to split into chunks.",
        example="RAG means Retrieval-Augmented Generation. Guardrails protect LLMs from prompt injections."
    )
    chunk_size: int = Field(
        default=1000,
        ge=50,
        le=5000,
        description="Character size of each chunk."
    )
    overlap: int = Field(
        default=150,
        ge=0,
        le=1000,
        description="Overlap character count between consecutive chunks."
    )


class ChunkResponse(BaseModel):
    original_length: int
    chunks_count: int
    chunks: List[str]


class TextExtractionResponse(BaseModel):
    filename: str
    character_count: int
    content_preview: str
    full_text: str


class DocumentScanResponse(BaseModel):
    safe: bool
    message: str
    prompt_injection_findings: List[str]
    secret_findings: List[str]


class DocumentSummary(BaseModel):
    filename: str
    roles: List[str]
    chunk_count: int


class DocumentListResponse(BaseModel):
    total_chunks: int
    unique_documents_count: int
    documents: List[DocumentSummary]

