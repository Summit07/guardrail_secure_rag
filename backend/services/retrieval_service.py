from typing import Tuple, List, Dict, Any
from langchain_core.documents import Document
from langchain_rag.vectorstore import get_rbac_retriever


def retrieve_langchain_documents(
    question: str,
    role: str,
    top_k: int = 5
) -> List[Document]:
    """
    Retrieves LangChain Document chunks enforcing Role-Based Access Control (RBAC).
    """
    retriever = get_rbac_retriever(role=role, top_k=top_k)
    return retriever.invoke(question)


def retrieve_documents(
    question: str,
    role: str,
    top_k: int = 5
) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Retrieves documents from LangChain Chroma vector store, returning raw texts and metadatas.
    Preserves signature for router compatibility.
    """
    docs = retrieve_langchain_documents(question, role, top_k)
    documents = [doc.page_content for doc in docs]
    metadatas = [doc.metadata for doc in docs]
    return documents, metadatas
