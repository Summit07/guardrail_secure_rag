from pathlib import Path
from typing import List, Tuple
import hashlib
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from fastapi import HTTPException


def get_text_splitter(chunk_size: int = 1000, chunk_overlap: int = 150) -> RecursiveCharacterTextSplitter:
    """
    Returns a configured LangChain RecursiveCharacterTextSplitter.
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", " ", ""]
    )


def load_and_extract_text(file_path: Path) -> Tuple[str, List[Document]]:
    """
    Loads text using LangChain Document Loaders.
    Returns the combined raw text and the raw loaded Document objects.
    """
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        try:
            loader = PyPDFLoader(str(file_path))
            docs = loader.load()
            combined_text = "\n".join([doc.page_content for doc in docs if doc.page_content])
            return combined_text, docs
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Could not read PDF with LangChain: {str(e)}"
            )
    elif suffix == ".txt":
        try:
            loader = TextLoader(str(file_path), encoding="utf-8")
            docs = loader.load()
            combined_text = "\n".join([doc.page_content for doc in docs])
            return combined_text, docs
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Could not read TXT file with LangChain: {str(e)}"
            )
    else:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported."
        )


def load_and_split_document(
    file_path: Path,
    filename: str,
    role: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150
) -> List[Document]:
    """
    Loads a file, extracts its text, and splits it into LangChain Document chunks
    tagged with security metadata (filename, role, chunk_index, chunk_id).
    """
    _, raw_docs = load_and_extract_text(file_path)
    splitter = get_text_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    split_docs = splitter.split_documents(raw_docs)

    enriched_docs: List[Document] = []
    for idx, doc in enumerate(split_docs):
        content = doc.page_content.strip()
        if not content:
            continue
        chunk_id = hashlib.sha256(
            f"{filename}-{idx}-{content}".encode("utf-8")
        ).hexdigest()
        
        metadata = {
            "filename": filename,
            "role": role,
            "chunk_index": str(idx),
            "chunk_id": chunk_id
        }
        enriched_docs.append(Document(page_content=content, metadata=metadata))

    return enriched_docs


def split_raw_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 150) -> List[str]:
    """
    Splits arbitrary text using LangChain RecursiveCharacterTextSplitter.
    """
    splitter = get_text_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return splitter.split_text(text)
