from typing import List, Optional
from fastapi import APIRouter, Query, HTTPException
from core.security_patterns import (
    PROMPT_INJECTION_PATTERNS,
    SECRET_PATTERNS,
    PII_PATTERNS,
    OUTPUT_LEAKAGE_PATTERNS,
    scan_patterns
)
from core.rate_limiter import get_rate_limit_status, reset_rate_limit
from core.logger import read_security_logs, clear_security_logs
from services.guardrail_service import (
    inspect_input_security,
    moderation_check,
    secure_retrieved_context,
    validate_output
)
from models.guardrail import (
    InputSecurityCheckRequest,
    InputSecurityCheckResponse,
    ModerationCheckRequest,
    ModerationCheckResponse,
    ContextSecurityCheckRequest,
    ContextSecurityCheckResponse,
    OutputValidationRequest,
    OutputValidationResponse,
    SecurityLogEntry
)

router = APIRouter(prefix="/guardrails", tags=["Guardrails & Security Controls"])


@router.post(
    "/check-input",
    response_model=InputSecurityCheckResponse,
    summary="Evaluate Input Guardrail (Injection / Secret / PII)",
    description="Inspects user input query against prompt injection, credential, and PII detection patterns."
)
def evaluate_input_guardrail(request: InputSecurityCheckRequest):
    return inspect_input_security(request.text)


@router.post(
    "/moderation",
    response_model=ModerationCheckResponse,
    summary="Evaluate Content Moderation (OpenAI)",
    description="Tests text against OpenAI omni-moderation safety standards."
)
def evaluate_moderation(request: ModerationCheckRequest):
    try:
        safe = moderation_check(request.text)
        return {
            "is_safe": safe,
            "flagged": not safe,
            "details": "Safe content" if safe else "Flagged by OpenAI moderation safety filter"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/scan-retrieved-context",
    response_model=ContextSecurityCheckResponse,
    summary="Evaluate Retrieved Context Security Filter",
    description="Simulates retrieved chunks to demonstrate how malicious chunks are isolated and excluded."
)
def evaluate_context_guardrail(request: ContextSecurityCheckRequest):
    docs = [item.content for item in request.documents]
    meta = [{"filename": item.filename} for item in request.documents]

    safe_docs, safe_meta = secure_retrieved_context(docs, meta)

    safe_items = [
        {"filename": m.get("filename"), "content": d}
        for d, m in zip(safe_docs, safe_meta)
    ]

    safe_doc_set = set(safe_docs)
    blocked_items = [
        {"filename": item.filename, "content": item.content, "reason": "Prompt injection or secret detected"}
        for item in request.documents
        if item.content not in safe_doc_set
    ]

    return {
        "total_input_documents": len(request.documents),
        "safe_documents_count": len(safe_items),
        "blocked_documents_count": len(blocked_items),
        "safe_documents": safe_items,
        "blocked_documents": blocked_items
    }


@router.post(
    "/validate-output",
    response_model=OutputValidationResponse,
    summary="Evaluate Output Guardrail",
    description="Scans LLM output text for sensitive credentials, PII, and system instruction leakage."
)
def evaluate_output_guardrail(request: OutputValidationRequest):
    secrets = scan_patterns(request.answer, SECRET_PATTERNS)
    pii = scan_patterns(request.answer, PII_PATTERNS)
    leakage = scan_patterns(request.answer, OUTPUT_LEAKAGE_PATTERNS)

    is_safe, sanitized_or_reason = validate_output(request.answer)

    return {
        "is_safe": is_safe,
        "secret_findings": secrets,
        "pii_findings": pii,
        "prompt_leakage_findings": leakage,
        "sanitized_answer": sanitized_or_reason if is_safe else "[REDACTED BY GUARDRAIL]",
        "rejection_reason": sanitized_or_reason if not is_safe else None
    }


@router.get(
    "/patterns",
    summary="List Active Security Patterns",
    description="Returns all regular expressions currently used for prompt injection, secrets, PII, and leakage detection."
)
def get_security_patterns():
    return {
        "prompt_injection_patterns": PROMPT_INJECTION_PATTERNS,
        "secret_patterns": SECRET_PATTERNS,
        "pii_patterns": PII_PATTERNS,
        "output_leakage_patterns": OUTPUT_LEAKAGE_PATTERNS
    }


@router.get(
    "/logs",
    response_model=List[SecurityLogEntry],
    summary="View Security Audit Logs",
    description="Reads and filters recent security log events recorded in security.log."
)
def get_security_logs(
    limit: int = Query(50, ge=1, le=500, description="Max log entries to return"),
    event_filter: Optional[str] = Query(None, description="Filter logs by event name (e.g. INJECTION, BLOCKED, SECRET)")
):
    return read_security_logs(limit=limit, event_filter=event_filter)


@router.delete(
    "/logs",
    summary="Clear Security Audit Logs",
    description="Clears the security log file."
)
def purge_security_logs():
    return clear_security_logs()


@router.get(
    "/rate-limit-status",
    summary="Check Rate Limit Status",
    description="Checks the current sliding-window request count and remaining quota for a given role/client."
)
def check_rate_limit(client_id: str = Query("student", description="Client identifier or role")):
    return get_rate_limit_status(client_id)


@router.post(
    "/rate-limit-reset",
    summary="Reset Rate Limit Tracker",
    description="Resets the in-memory rate limit tracker for a client or all clients."
)
def reset_limit(client_id: Optional[str] = Query(None, description="Specific client ID or omit to reset all")):
    return reset_rate_limit(client_id)

