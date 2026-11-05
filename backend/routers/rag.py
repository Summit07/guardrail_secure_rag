from fastapi import APIRouter
from models.rag import AskRequest, AskResponse
from services.rag_service import execute_secure_rag

router = APIRouter(tags=["RAG Pipeline (End-to-End)"])


@router.post(
    "/ask",
    response_model=AskResponse,
    summary="Secure RAG Query (Primary Endpoint)",
    description="""
Executes the full Secure RAG pipeline:
1. **Rate Limiting Check**
2. **Input Security Guardrail** (Regex pattern scans for injection, secrets, PII)
3. **OpenAI Moderation Guardrail**
4. **Vector Retrieval with RBAC** (`student` vs `admin`)
5. **Retrieved Context Guardrail** (Filters malicious or leaked chunks)
6. **Safe Prompt Construction** (Untrusted data delimiters + 10 security instructions)
7. **LLM Generation**
8. **Output Guardrail** (Detects credential leaks, PII, prompt disclosure)
"""
)
def ask_question(request: AskRequest):
    """
    Primary RAG endpoint matching original main.py signature.
    """
    return execute_secure_rag(
        question=request.question,
        role=request.role
    )


@router.post(
    "/rag/ask",
    response_model=AskResponse,
    summary="Secure RAG Query (Namespaced Alias)",
    description="Namespaced alias for /ask under the /rag prefix."
)
def rag_ask(request: AskRequest):
    return execute_secure_rag(
        question=request.question,
        role=request.role
    )

