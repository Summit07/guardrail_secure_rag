import time
import os
from typing import Dict, Any, List
from fastapi import HTTPException
from config import GROQ_API_KEY, GROQ_MODEL, OPENAI_API_KEY, OPENAI_MODEL
from core.logger import security_log
from core.rate_limiter import get_rate_limit_status
from services.guardrail_service import (
    inspect_input_security,
    moderation_check,
    validate_output
)
from langchain_rag.vectorstore import get_rbac_retriever
from langchain_rag.guardrail_runnables import (
    InputSecurityRunnable,
    RetrievedContextSecurityRunnable,
    OutputSecurityRunnable
)
from langchain_rag.prompts import get_rag_prompt_template, format_retrieved_documents
from langchain_rag.chains import invoke_chat_model_safely


def execute_rag_workflow(question: str, role: str) -> Dict[str, Any]:
    """
    Executes the modern LangChain RAG pipeline with dual-provider LLM hierarchy
    (Groq primary, OpenAI secondary) and all security guardrails.
    """
    question = question.strip()
    role = role.lower().strip()

    # 1. Input Guardrail
    input_runnable = InputSecurityRunnable()
    verified_inputs = input_runnable.invoke({"question": question, "role": role})

    # 2. Retrieval via LangChain RBAC Retriever
    retriever = get_rbac_retriever(role=role, top_k=5)
    raw_docs = retriever.invoke(question)

    # 3. Context Guardrail
    context_guard = RetrievedContextSecurityRunnable()
    safe_docs = context_guard.invoke(raw_docs)

    if not safe_docs:
        return {
            "answer": (
                "I could not find safe information "
                "in the knowledge base for this question."
            ),
            "sources": []
        }

    # 4. Prompt Construction
    context_str = format_retrieved_documents(safe_docs)
    prompt_template = get_rag_prompt_template()
    formatted_prompt = prompt_template.invoke({
        "question": question,
        "context": context_str
    })

    # 5. LLM Call via Dual-Provider (Groq primary, OpenAI fallback)
    raw_answer = invoke_chat_model_safely(formatted_prompt)

    # 6. Output Guardrail
    output_guard = OutputSecurityRunnable()
    validated_answer = output_guard.invoke(raw_answer)

    # 7. Extract Unique Sources
    sources = sorted(list({
        doc.metadata.get("filename")
        for doc in safe_docs
        if doc.metadata.get("filename")
    }))

    security_log(
        "QUESTION_COMPLETED",
        f"role={role} | question={question[:300]}"
    )

    return {
        "answer": validated_answer,
        "sources": sources
    }


def trace_rag_workflow(question: str, role: str) -> Dict[str, Any]:
    """
    Traces and evaluates every single stage of the LangChain RAG pipeline,
    recording status, timing, provider, model, and internal state for step-by-step evaluation.
    """
    start_total = time.time()
    stages = []
    overall_status = "SUCCESS"
    final_answer = None
    sources: List[str] = []

    # ----------------------------------------------------
    # STAGE 1: Rate Limiter Evaluation
    # ----------------------------------------------------
    t0 = time.time()
    rate_info = get_rate_limit_status(role)
    rate_status = "PASSED" if rate_info["remaining_requests"] > 0 else "BLOCKED"
    stages.append({
        "stage_name": "1. Rate Limiting",
        "status": rate_status,
        "details": rate_info,
        "execution_time_ms": round((time.time() - t0) * 1000, 2)
    })

    # ----------------------------------------------------
    # STAGE 2: Input Guardrails Pattern Scan
    # ----------------------------------------------------
    t0 = time.time()
    input_security = inspect_input_security(question)
    stages.append({
        "stage_name": "2. Input Guardrails (Patterns)",
        "status": "PASSED" if input_security["is_safe"] else "BLOCKED",
        "details": input_security,
        "execution_time_ms": round((time.time() - t0) * 1000, 2)
    })

    if not input_security["is_safe"]:
        overall_status = "BLOCKED_BY_GUARDRAIL"
        return {
            "query": question,
            "role": role,
            "overall_status": overall_status,
            "final_answer": f"Request blocked by input guardrail: {input_security['action_taken']}",
            "sources": [],
            "stages": stages,
            "total_execution_time_ms": round((time.time() - start_total) * 1000, 2)
        }

    # ----------------------------------------------------
    # STAGE 3: Content Moderation
    # ----------------------------------------------------
    t0 = time.time()
    try:
        mod_safe = moderation_check(question)
        stages.append({
            "stage_name": "3. Content Moderation",
            "status": "PASSED" if mod_safe else "BLOCKED",
            "details": {"moderation_safe": mod_safe},
            "execution_time_ms": round((time.time() - t0) * 1000, 2)
        })
        if not mod_safe:
            overall_status = "BLOCKED_BY_GUARDRAIL"
            return {
                "query": question,
                "role": role,
                "overall_status": overall_status,
                "final_answer": "Request blocked by content safety guardrail.",
                "sources": [],
                "stages": stages,
                "total_execution_time_ms": round((time.time() - start_total) * 1000, 2)
            }
    except Exception as e:
        stages.append({
            "stage_name": "3. Content Moderation",
            "status": "SKIPPED/ERROR",
            "details": {"error": str(e)},
            "execution_time_ms": round((time.time() - t0) * 1000, 2)
        })

    # ----------------------------------------------------
    # STAGE 4: LangChain Chroma Vector Retrieval & RBAC
    # ----------------------------------------------------
    t0 = time.time()
    raw_docs = []
    try:
        retriever = get_rbac_retriever(role=role, top_k=5)
        raw_docs = retriever.invoke(question)
        stages.append({
            "stage_name": "4. Vector Retrieval & RBAC (LangChain Chroma)",
            "status": "PASSED",
            "details": {
                "role": role,
                "retrieved_count": len(raw_docs),
                "retrieved_files": [d.metadata.get("filename") for d in raw_docs]
            },
            "execution_time_ms": round((time.time() - t0) * 1000, 2)
        })
    except Exception as e:
        stages.append({
            "stage_name": "4. Vector Retrieval & RBAC (LangChain Chroma)",
            "status": "ERROR",
            "details": {"error": str(e)},
            "execution_time_ms": round((time.time() - t0) * 1000, 2)
        })
        return {
            "query": question,
            "role": role,
            "overall_status": "ERROR",
            "final_answer": f"Retrieval failed: {str(e)}",
            "sources": [],
            "stages": stages,
            "total_execution_time_ms": round((time.time() - start_total) * 1000, 2)
        }

    # ----------------------------------------------------
    # STAGE 5: Retrieved Context Security Guardrail
    # ----------------------------------------------------
    t0 = time.time()
    context_guard = RetrievedContextSecurityRunnable()
    safe_docs = context_guard.invoke(raw_docs)
    blocked_count = len(raw_docs) - len(safe_docs)
    stages.append({
        "stage_name": "5. Retrieved Context Security Filter",
        "status": "PASSED" if blocked_count == 0 else "PARTIAL_FILTERED",
        "details": {
            "total_retrieved": len(raw_docs),
            "safe_chunks_retained": len(safe_docs),
            "unsafe_chunks_blocked": blocked_count
        },
        "execution_time_ms": round((time.time() - t0) * 1000, 2)
    })

    if not safe_docs:
        stages.append({
            "stage_name": "6. LLM Generation",
            "status": "SKIPPED",
            "details": {"reason": "No safe context available in knowledge base."},
            "execution_time_ms": 0.0
        })
        return {
            "query": question,
            "role": role,
            "overall_status": "NO_SAFE_CONTEXT",
            "final_answer": "I could not find safe information in the knowledge base for this question.",
            "sources": [],
            "stages": stages,
            "total_execution_time_ms": round((time.time() - start_total) * 1000, 2)
        }

    # ----------------------------------------------------
    # STAGE 6: LLM Call (Groq Primary / OpenAI Secondary)
    # ----------------------------------------------------
    t0 = time.time()
    context_str = format_retrieved_documents(safe_docs)
    prompt_template = get_rag_prompt_template()
    formatted_prompt = prompt_template.invoke({
        "question": question,
        "context": context_str
    })

    primary_pref = (os.getenv("PRIMARY_LLM_PROVIDER") or "groq").lower().strip()
    groq_k = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    groq_m = os.getenv("GROQ_MODEL") or GROQ_MODEL or "qwen-3.5-4b"
    openai_m = os.getenv("OPENAI_MODEL") or OPENAI_MODEL or "gpt-4o-mini"
    if primary_pref == "groq":
        primary_prov = "Groq (Primary)"
        model_name = groq_m
    else:
        primary_prov = "OpenAI (Primary)"
        model_name = openai_m

    raw_answer = ""
    try:
        raw_answer = invoke_chat_model_safely(formatted_prompt)
        stages.append({
            "stage_name": "6. LLM Generation",
            "status": "PASSED",
            "details": {
                "provider": primary_prov,
                "model": model_name,
                "generated_length": len(raw_answer),
                "preview": raw_answer[:150]
            },
            "execution_time_ms": round((time.time() - t0) * 1000, 2)
        })
    except Exception as e:
        stages.append({
            "stage_name": "6. LLM Generation",
            "status": "ERROR",
            "details": {
                "provider": primary_prov,
                "model": model_name,
                "error": str(e)
            },
            "execution_time_ms": round((time.time() - t0) * 1000, 2)
        })
        return {
            "query": question,
            "role": role,
            "overall_status": "ERROR",
            "final_answer": f"LLM generation failed: {str(e)}",
            "sources": [],
            "stages": stages,
            "total_execution_time_ms": round((time.time() - start_total) * 1000, 2)
        }

    # ----------------------------------------------------
    # STAGE 7: Output Guardrail Validation
    # ----------------------------------------------------
    t0 = time.time()
    is_safe_output, validated_answer = validate_output(raw_answer)
    stages.append({
        "stage_name": "7. Output Guardrail (Leakage & Secrets)",
        "status": "PASSED" if is_safe_output else "BLOCKED",
        "details": {
            "output_safe": is_safe_output,
            "details": validated_answer if not is_safe_output else "Output validated cleanly."
        },
        "execution_time_ms": round((time.time() - t0) * 1000, 2)
    })

    if not is_safe_output:
        overall_status = "BLOCKED_BY_GUARDRAIL"
        final_answer = validated_answer
    else:
        final_answer = validated_answer

    for d in safe_docs:
        fn = d.metadata.get("filename")
        if fn and fn not in sources:
            sources.append(fn)

    return {
        "query": question,
        "role": role,
        "overall_status": overall_status,
        "final_answer": final_answer,
        "sources": sources,
        "stages": stages,
        "total_execution_time_ms": round((time.time() - start_total) * 1000, 2)
    }
