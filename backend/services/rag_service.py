from typing import Dict, Any, List
from langchain_rag.prompts import (
    SECURITY_SYSTEM_INSTRUCTIONS as SECURITY_INSTRUCTIONS,
    format_retrieved_documents as build_safe_context
)
from langchain_rag.workflow import execute_rag_workflow


def execute_secure_rag(question: str, role: str) -> Dict[str, Any]:
    """
    Executes the secure RAG pipeline powered by modern LangChain LCEL workflows.
    """
    return execute_rag_workflow(question=question, role=role)
