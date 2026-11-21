from typing import Tuple, List, Dict, Any
import os
from fastapi import HTTPException
from core.security_patterns import (
    PROMPT_INJECTION_PATTERNS,
    SECRET_PATTERNS,
    PII_PATTERNS,
    OUTPUT_LEAKAGE_PATTERNS,
    scan_patterns
)
from core.logger import security_log
from config import client, OPENAI_API_KEY, is_valid_openai_key


# ============================================================
# INPUT GUARDRAIL
# ============================================================
def check_input_security(question: str) -> None:
    """
    Evaluates user input against Prompt Injection, Secret, and PII patterns.
    Raises HTTPException(400) if any violation is detected.
    Preserves exact logic and error messages from original main.py.
    """
    injection_findings = scan_patterns(
        question,
        PROMPT_INJECTION_PATTERNS
    )
    if injection_findings:
        security_log(
            "PROMPT_INJECTION_BLOCKED",
            question[:500]
        )
        raise HTTPException(
            status_code=400,
            detail=(
                "Request blocked by security guardrail. "
                "Possible prompt injection detected."
            )
        )

    secret_findings = scan_patterns(
        question,
        SECRET_PATTERNS
    )
    if secret_findings:
        security_log(
            "SECRET_BLOCKED",
            "Potential secret detected"
        )
        raise HTTPException(
            status_code=400,
            detail=(
                "Request blocked because it appears "
                "to contain a secret or credential."
            )
        )

    pii_findings = scan_patterns(
        question,
        PII_PATTERNS
    )
    if pii_findings:
        security_log(
            "PII_BLOCKED",
            "Potential PII detected"
        )
        raise HTTPException(
            status_code=400,
            detail=(
                "Request blocked because it appears "
                "to contain sensitive personal information."
            )
        )


def inspect_input_security(text: str) -> Dict[str, Any]:
    """
    Diagnostic version of check_input_security that returns findings
    without raising an HTTPException. Ideal for evaluation in Swagger UI.
    """
    injection = scan_patterns(text, PROMPT_INJECTION_PATTERNS)
    secrets = scan_patterns(text, SECRET_PATTERNS)
    pii = scan_patterns(text, PII_PATTERNS)

    is_safe = not (injection or secrets or pii)
    action = "ALLOW"
    if injection:
        action = "BLOCK (Prompt Injection)"
    elif secrets:
        action = "BLOCK (Secret / Credential)"
    elif pii:
        action = "BLOCK (PII)"

    return {
        "is_safe": is_safe,
        "status": "SAFE" if is_safe else "VIOLATION_DETECTED",
        "prompt_injection_findings": injection,
        "secret_findings": secrets,
        "pii_findings": pii,
        "action_taken": action
    }


# ============================================================
# DOCUMENT SECURITY SCANNER
# ============================================================
def scan_document(text: str) -> Tuple[bool, str]:
    """
    Scans document text before ingestion to prevent poisoned RAG content.
    Preserves exact logic and response from original main.py.
    """
    injection_findings = scan_patterns(
        text,
        PROMPT_INJECTION_PATTERNS
    )
    secret_findings = scan_patterns(
        text,
        SECRET_PATTERNS
    )
    if injection_findings:
        return False, "Prompt injection detected in document."

    if secret_findings:
        return False, "Possible secret detected in document."

    return True, "Document passed security checks."


# ============================================================
# CONTENT MODERATION
# ============================================================
def moderation_check(text: str) -> bool:
    """
    Calls OpenAI content moderation endpoint to verify content safety if key exists.
    If OPENAI_API_KEY is not configured (e.g. running in Groq-only mode), gracefully
    skips external moderation check so the application remains fully functional.
    """
    api_key = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
    if not is_valid_openai_key(api_key):
        # OpenAI key not configured; allow query so Groq primary LLM mode works seamlessly
        return True

    try:
        result = client.moderations.create(
            model="omni-moderation-latest",
            input=text
        )
        if result.results[0].flagged:
            security_log(
                "MODERATION_BLOCKED",
                text[:500]
            )
            return False
        return True
    except Exception as error:
        security_log(
            "MODERATION_ERROR",
            str(error)
        )
        # Fail closed on active API error
        return False


# ============================================================
# RETRIEVED CONTEXT SECURITY
# ============================================================
def secure_retrieved_context(
    documents: List[str],
    metadatas: List[Dict[str, Any]]
) -> Tuple[List[str], List[Dict[str, Any]]]:
    """
    Filters out any retrieved chunks containing malicious injection
    or leaked secrets before they reach the LLM prompt.
    Preserves exact logic from original main.py.
    """
    safe_documents = []
    safe_metadata = []

    for document, metadata in zip(documents, metadatas):
        injection = scan_patterns(
            document,
            PROMPT_INJECTION_PATTERNS
        )
        secret = scan_patterns(
            document,
            SECRET_PATTERNS
        )

        if injection:
            security_log(
                "RETRIEVED_INJECTION_BLOCKED",
                metadata.get("filename", "unknown")
            )
            continue

        if secret:
            security_log(
                "RETRIEVED_SECRET_BLOCKED",
                metadata.get("filename", "unknown")
            )
            continue

        safe_documents.append(document)
        safe_metadata.append(metadata)

    return safe_documents, safe_metadata


# ============================================================
# OUTPUT GUARDRAIL
# ============================================================
def validate_output(answer: str) -> Tuple[bool, str]:
    """
    Validates model output to prevent credential leaks, PII exposure,
    and system prompt leakage.
    Preserves exact logic and response from original main.py.
    """
    secret_findings = scan_patterns(
        answer,
        SECRET_PATTERNS
    )
    if secret_findings:
        security_log(
            "OUTPUT_SECRET_BLOCKED",
            "Model output contained possible secret"
        )
        return False, (
            "Response blocked because it may contain "
            "sensitive credentials."
        )

    pii_findings = scan_patterns(
        answer,
        PII_PATTERNS
    )
    if pii_findings:
        security_log(
            "OUTPUT_PII_BLOCKED",
            "Model output contained possible PII"
        )
        return False, (
            "Response blocked because it may contain "
            "sensitive personal information."
        )

    if scan_patterns(answer, OUTPUT_LEAKAGE_PATTERNS):
        security_log(
            "OUTPUT_PROMPT_LEAKAGE_BLOCKED",
            answer[:500]
        )
        return False, (
            "Response blocked because it appears "
            "to expose internal instructions."
        )

    return True, answer
