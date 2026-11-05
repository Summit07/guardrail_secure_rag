import re
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from config import DOCUMENT_DIR
from core.logger import security_log
from services.document_service import extract_text, chunk_text
from services.guardrail_service import scan_document
from services.vector_service import (
    add_document_chunks,
    list_indexed_documents,
    delete_document_by_filename,
    clear_all_documents
)
from models.document import (
    IngestResponse,
    ChunkRequest,
    ChunkResponse,
    TextExtractionResponse,
    DocumentScanResponse,
    DocumentListResponse
)
from core.security_patterns import (
    PROMPT_INJECTION_PATTERNS,
    SECRET_PATTERNS,
    scan_patterns
)

router = APIRouter(tags=["Document Ingestion & Management"])


# ============================================================
# PRIMARY INGESTION ENDPOINT (Original main.py specification)
# ============================================================
@router.post(
    "/ingest",
    response_model=IngestResponse,
    summary="Ingest Document with Security Guardrails",
    description="""
Uploads, security scans, extracts, chunks, embeds, and indexes a PDF or TXT document into ChromaDB.

**Security Controls Applied:**
1. **File Type Validation**: Only `.pdf` and `.txt` are permitted.
2. **File Size Limit**: Maximum file size is 10 MB.
3. **Role Validation**: Enforces role tagging (`student` or `admin`).
4. **Pre-Ingestion Security Scanner**: Inspects content for prompt injections and leaked secrets.
5. **Sanitization**: Safe filename generation to prevent directory traversal.
"""
)
async def ingest_document(
    file: UploadFile = File(..., description="Document file (.pdf or .txt) to ingest"),
    role: str = Query(default="student", description="Role access level: 'student' or 'admin'")
):
    if role not in ["student", "admin"]:
        raise HTTPException(
            status_code=400,
            detail="Role must be student or admin."
        )

    filename = Path(file.filename).name
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".txt"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are allowed."
        )

    file_bytes = await file.read()

    if len(file_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Maximum file size is 10 MB."
        )

    safe_name = re.sub(
        r"[^a-zA-Z0-9._-]",
        "_",
        filename
    )

    file_path = DOCUMENT_DIR / safe_name
    file_path.write_bytes(file_bytes)

    try:
        text = extract_text(file_path)
    except Exception as error:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=f"Could not read document: {error}"
        )

    if not text.strip():
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Document does not contain readable text."
        )

    safe, message = scan_document(text)

    if not safe:
        security_log(
            "DOCUMENT_BLOCKED",
            f"{filename} | {message}"
        )
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail=message
        )

    chunks = chunk_text(text)

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No usable text chunks found."
        )

    add_document_chunks(filename=filename, role=role, chunks=chunks)

    security_log(
        "DOCUMENT_INGESTED",
        f"{filename} | role={role} | chunks={len(chunks)}"
    )

    return {
        "message": "Document ingested successfully.",
        "filename": filename,
        "role": role,
        "chunks": len(chunks)
    }


# ============================================================
# EVALUATION & TESTING ENDPOINTS FOR SWAGGER
# ============================================================
@router.post(
    "/documents/extract-text",
    response_model=TextExtractionResponse,
    summary="Evaluate Text Extraction (PDF / TXT)",
    description="Upload a document to inspect plain text extraction without modifying vector storage."
)
async def evaluate_text_extraction(
    file: UploadFile = File(..., description="PDF or TXT file to extract text from")
):
    filename = Path(file.filename).name
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".txt"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are allowed."
        )

    safe_name = "preview_" + re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
    temp_path = DOCUMENT_DIR / safe_name
    file_bytes = await file.read()
    temp_path.write_bytes(file_bytes)

    try:
        text = extract_text(temp_path)
    finally:
        temp_path.unlink(missing_ok=True)

    return {
        "filename": filename,
        "character_count": len(text),
        "content_preview": text[:500] + ("..." if len(text) > 500 else ""),
        "full_text": text
    }


@router.post(
    "/documents/chunk-text",
    response_model=ChunkResponse,
    summary="Evaluate Text Chunking",
    description="Test chunking parameters (chunk_size, overlap) on arbitrary text."
)
def evaluate_chunking(request: ChunkRequest):
    chunks = chunk_text(
        text=request.text,
        chunk_size=request.chunk_size,
        overlap=request.overlap
    )
    return {
        "original_length": len(request.text),
        "chunks_count": len(chunks),
        "chunks": chunks
    }


@router.post(
    "/documents/scan",
    response_model=DocumentScanResponse,
    summary="Evaluate Document Security Scanner",
    description="Tests raw text against pre-ingestion guardrails to detect prompt injections or secrets."
)
def evaluate_document_scan(text: str = Query(..., description="Document text content to scan")):
    safe, message = scan_document(text)
    injections = scan_patterns(text, PROMPT_INJECTION_PATTERNS)
    secrets = scan_patterns(text, SECRET_PATTERNS)
    return {
        "safe": safe,
        "message": message,
        "prompt_injection_findings": injections,
        "secret_findings": secrets
    }


@router.get(
    "/documents",
    response_model=DocumentListResponse,
    summary="List All Indexed Documents",
    description="Retrieves a list of all documents and chunks currently stored in ChromaDB."
)
def get_indexed_documents():
    return list_indexed_documents()


@router.delete(
    "/documents/{filename}",
    summary="Delete Document by Filename",
    description="Removes all chunks of a specific document from ChromaDB."
)
def delete_document(filename: str):
    count = delete_document_by_filename(filename)
    if count == 0:
        raise HTTPException(status_code=404, detail=f"No document found with filename '{filename}'")
    return {"message": f"Successfully deleted {count} chunk(s) for document '{filename}'"}


@router.delete(
    "/documents",
    summary="Clear All Documents",
    description="Purges all indexed documents and clears the ChromaDB collection."
)
def purge_documents(confirm: bool = Query(False, description="Set to true to confirm deletion")):
    if not confirm:
        raise HTTPException(status_code=400, detail="Confirmation required. Set confirm=true.")
    deleted_count = clear_all_documents()
    return {"message": f"Cleared ChromaDB collection. Removed {deleted_count} total chunk(s)."}

