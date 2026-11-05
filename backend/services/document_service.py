import re
from pathlib import Path
from typing import List
from pypdf import PdfReader
from fastapi import HTTPException


# ============================================================
# TEXT EXTRACTION
# ============================================================
def extract_text(file_path: Path) -> str:
    """
    Extracts plain text from a supported document file (.pdf or .txt).
    Preserves exact behavior from original implementation.
    """
    if file_path.suffix.lower() == ".pdf":
        reader = PdfReader(str(file_path))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n".join(pages)
    elif file_path.suffix.lower() == ".txt":
        return file_path.read_text(
            encoding="utf-8",
            errors="ignore"
        )
    else:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported."
        )


# ============================================================
# TEXT CHUNKING
# ============================================================
def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150
) -> List[str]:
    """
    Splits text into overlapping chunks.
    Preserves exact sliding window algorithm from original implementation.
    """
    text = re.sub(r"\s+", " ", text).strip()
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        if chunk.strip():
            chunks.append(chunk.strip())

        start = end - overlap

        if start < 0:
            start = 0

        if end >= len(text):
            break

    return chunks

