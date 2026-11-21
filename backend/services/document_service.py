from pathlib import Path
from typing import List
from langchain_rag.loaders import (
    load_and_extract_text,
    split_raw_text,
    load_and_split_document
)


# ============================================================
# TEXT EXTRACTION (Powered by LangChain Document Loaders)
# ============================================================
def extract_text(file_path: Path) -> str:
    """
    Extracts text using LangChain Document Loaders (PyPDFLoader, TextLoader).
    """
    text, _ = load_and_extract_text(file_path)
    return text


# ============================================================
# TEXT CHUNKING (Powered by LangChain RecursiveCharacterTextSplitter)
# ============================================================
def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150
) -> List[str]:
    """
    Splits text into chunks using LangChain RecursiveCharacterTextSplitter.
    """
    return split_raw_text(text=text, chunk_size=chunk_size, chunk_overlap=overlap)
