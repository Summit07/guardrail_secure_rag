from typing import List, Dict, Any, Optional
from langchain_core.runnables import RunnableSerializable, RunnableConfig
from langchain_core.documents import Document
from fastapi import HTTPException
from core.rate_limiter import rate_limit
from core.logger import security_log
from core.security_patterns import (
    PROMPT_INJECTION_PATTERNS,
    SECRET_PATTERNS,
    scan_patterns
)
from services.guardrail_service import (
    check_input_security,
    moderation_check,
    validate_output
)


class InputSecurityRunnable(RunnableSerializable[Dict[str, Any], Dict[str, Any]]):
    """
    LangChain Runnable that enforces:
    1. Sliding-window rate limiting per role/client
    2. Input pattern detection (Prompt Injection, Secrets, PII)
    3. OpenAI content safety moderation
    """
    def invoke(self, input_val: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, Any]:
        question = input_val.get("question", "").strip()
        role = input_val.get("role", "student").lower().strip()

        if role not in ["student", "admin"]:
            raise HTTPException(
                status_code=400,
                detail="Role must be student or admin."
            )

        # 1. Rate Limiter
        rate_limit(client_id=role)

        # 2. Input Security Scanner
        check_input_security(question)

        # 3. Moderation Check
        if not moderation_check(question):
            raise HTTPException(
                status_code=400,
                detail="Request blocked by content safety guardrail."
            )

        return {"question": question, "role": role}


class RetrievedContextSecurityRunnable(RunnableSerializable[List[Document], List[Document]]):
    """
    LangChain Runnable that scans retrieved Document objects for indirect prompt injections
    and leaked credentials, filtering out any compromised chunks.
    """
    def invoke(self, docs: List[Document], config: Optional[RunnableConfig] = None) -> List[Document]:
        safe_docs: List[Document] = []
        for doc in docs:
            filename = doc.metadata.get("filename", "unknown")
            text = doc.page_content

            injection = scan_patterns(text, PROMPT_INJECTION_PATTERNS)
            secret = scan_patterns(text, SECRET_PATTERNS)

            if injection:
                security_log("RETRIEVED_INJECTION_BLOCKED", filename)
                continue

            if secret:
                security_log("RETRIEVED_SECRET_BLOCKED", filename)
                continue

            safe_docs.append(doc)

        return safe_docs


class OutputSecurityRunnable(RunnableSerializable[str, str]):
    """
    LangChain Runnable that scans generated text for leaked secrets,
    PII, or system instruction disclosure before returning to client.
    """
    def invoke(self, answer: str, config: Optional[RunnableConfig] = None) -> str:
        safe, validated_answer = validate_output(answer)
        if not safe:
            raise HTTPException(
                status_code=400,
                detail=validated_answer
            )
        return validated_answer
