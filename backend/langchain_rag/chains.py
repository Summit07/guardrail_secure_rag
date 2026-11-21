import os
from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import (
    RunnableLambda,
    RunnablePassthrough,
    RunnableSequence
)
from fastapi import HTTPException
from config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    GROQ_API_BASE,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    LLM_MODEL,
    PRIMARY_LLM_PROVIDER,
    SECONDARY_LLM_PROVIDER,
    ENABLE_LLM_FALLBACK
)
from core.logger import security_log
from langchain_rag.vectorstore import get_rbac_retriever
from langchain_rag.prompts import get_rag_prompt_template, format_retrieved_documents
from langchain_rag.guardrail_runnables import (
    InputSecurityRunnable,
    RetrievedContextSecurityRunnable,
    OutputSecurityRunnable
)

# Supported alternative Groq models if specific Qwen variant is unavailable on Groq endpoints
GROQ_FALLBACK_MODELS = [
    "qwen-2.5-32b",
    "qwen-2.5-coder-32b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant"
]


def get_groq_chat_model(model_name: Optional[str] = None) -> ChatOpenAI:
    """
    Returns a configured LangChain ChatOpenAI instance pointing to Groq's API endpoint.
    Primary option for LLM inference.
    """
    api_key = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    model = model_name or os.getenv("GROQ_MODEL") or GROQ_MODEL or "qwen-3.5-4b"
    api_base = os.getenv("GROQ_API_BASE") or GROQ_API_BASE or "https://api.groq.com/openai/v1"

    return ChatOpenAI(
        model=model,
        openai_api_key=api_key or "gsk-placeholder",
        openai_api_base=api_base,
        temperature=0.0
    )


def get_openai_chat_model(model_name: Optional[str] = None) -> ChatOpenAI:
    """
    Returns a configured LangChain ChatOpenAI instance for OpenAI.
    Secondary / Fallback option for LLM inference.
    """
    api_key = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
    model = model_name or os.getenv("OPENAI_MODEL") or OPENAI_MODEL or "gpt-4o-mini"

    return ChatOpenAI(
        model=model,
        openai_api_key=api_key or "sk-placeholder",
        temperature=0.0
    )


def get_chat_model() -> ChatOpenAI:
    """
    Returns the primary LLM model based on PRIMARY_LLM_PROVIDER.
    """
    primary = (os.getenv("PRIMARY_LLM_PROVIDER") or PRIMARY_LLM_PROVIDER or "groq").lower().strip()
    if primary == "openai":
        return get_openai_chat_model()
    return get_groq_chat_model()


def _call_groq(prompt_val: Any, groq_model: str) -> str:
    try:
        groq_llm = get_groq_chat_model(groq_model)
        response = groq_llm.invoke(prompt_val)
        return response.content
    except Exception as groq_err:
        err_str = str(groq_err).lower()
        security_log("GROQ_LLM_ERROR", f"Groq model {groq_model} failed: {str(groq_err)[:250]}")
        # If specific model name not found, try alternative Groq models
        if "model" in err_str and ("not found" in err_str or "does not exist" in err_str):
            for alt_model in GROQ_FALLBACK_MODELS:
                try:
                    alt_llm = get_groq_chat_model(alt_model)
                    response = alt_llm.invoke(prompt_val)
                    return response.content
                except Exception:
                    continue
        raise groq_err


def _call_openai(prompt_val: Any, openai_model: str) -> str:
    try:
        openai_llm = get_openai_chat_model(openai_model)
        response = openai_llm.invoke(prompt_val)
        return response.content
    except Exception as openai_err:
        security_log("OPENAI_LLM_ERROR", f"OpenAI model {openai_model} failed: {str(openai_err)[:250]}")
        if "gpt-5" in openai_model:
            try:
                fallback_mini = get_openai_chat_model("gpt-4o-mini")
                response = fallback_mini.invoke(prompt_val)
                return response.content
            except Exception:
                pass
        raise openai_err


def invoke_chat_model_safely(prompt_val: Any) -> str:
    """
    Invokes the LLM using a configurable dual-provider hierarchy:
    - Primary provider (defaults to Groq) is tried first.
    - If primary fails and ENABLE_LLM_FALLBACK is True, secondary provider (defaults to OpenAI) is tried.
    - The primary and secondary behavior can be switched dynamically from .env
      via PRIMARY_LLM_PROVIDER ("groq" or "openai") and SECONDARY_LLM_PROVIDER.
    """
    primary = (os.getenv("PRIMARY_LLM_PROVIDER") or PRIMARY_LLM_PROVIDER or "groq").lower().strip()
    _default_secondary = "openai" if primary == "groq" else "groq"
    secondary = (os.getenv("SECONDARY_LLM_PROVIDER") or os.getenv("FALLBACK_LLM_PROVIDER") or SECONDARY_LLM_PROVIDER or _default_secondary).lower().strip()
    if secondary == primary:
        secondary = _default_secondary
    fallback_enabled = os.getenv("ENABLE_LLM_FALLBACK", "true").lower() in ("true", "1", "yes")

    groq_key = os.getenv("GROQ_API_KEY") or GROQ_API_KEY
    openai_key = os.getenv("OPENAI_API_KEY") or OPENAI_API_KEY
    groq_model = os.getenv("GROQ_MODEL") or GROQ_MODEL or "qwen-3.5-4b"
    openai_model = os.getenv("OPENAI_MODEL") or OPENAI_MODEL or "gpt-4o-mini"

    has_groq = bool(groq_key and not groq_key.startswith("gsk-placeholder") and not groq_key.startswith("your_groq"))
    has_openai = bool(openai_key and not openai_key.startswith("sk-placeholder") and not openai_key.startswith("your_openai"))

    if not has_groq and not has_openai:
        raise HTTPException(
            status_code=503,
            detail=(
                "Neither GROQ_API_KEY nor OPENAI_API_KEY is configured. "
                "Please configure GROQ_API_KEY or OPENAI_API_KEY in your .env file."
            )
        )

    # Establish provider call sequence
    providers_to_try = [primary]
    if fallback_enabled and secondary and secondary != primary:
        providers_to_try.append(secondary)

    errors = []
    for idx, provider in enumerate(providers_to_try):
        is_fallback = idx > 0
        if provider == "groq":
            if not has_groq:
                errors.append("Groq: GROQ_API_KEY not configured or placeholder in .env")
                continue
            try:
                if is_fallback:
                    security_log("FALLBACK_TO_GROQ", f"Primary failed. Falling back to Groq ({groq_model})")
                return _call_groq(prompt_val, groq_model)
            except Exception as e:
                errors.append(f"Groq error: {str(e)}")
                if not fallback_enabled or idx == len(providers_to_try) - 1:
                    raise HTTPException(
                        status_code=500,
                        detail=f"Groq LLM call failed: {str(e)}"
                    )
        elif provider == "openai":
            if not has_openai:
                errors.append("OpenAI: OPENAI_API_KEY not configured or placeholder in .env")
                continue
            try:
                if is_fallback:
                    security_log("FALLBACK_TO_OPENAI", f"Primary failed. Falling back to OpenAI ({openai_model})")
                return _call_openai(prompt_val, openai_model)
            except Exception as e:
                errors.append(f"OpenAI error: {str(e)}")
                if not fallback_enabled or idx == len(providers_to_try) - 1:
                    raise HTTPException(
                        status_code=500,
                        detail=f"OpenAI LLM request failed: {str(e)}"
                    )

    raise HTTPException(
        status_code=500,
        detail=f"All configured LLM providers failed. Details: {'; '.join(errors)}"
    )


def build_lcel_rag_chain(role: str = "student", top_k: int = 5) -> RunnableSequence:
    """
    Constructs an end-to-end modern LangChain Expression Language (LCEL) RAG chain
    integrating all multi-layered security guardrails with primary/secondary LLM fallback.
    """
    retriever = get_rbac_retriever(role=role, top_k=top_k)
    context_filter = RetrievedContextSecurityRunnable()
    prompt_template = get_rag_prompt_template()
    output_guard = OutputSecurityRunnable()

    # Step 1: Input Guardrail
    input_guard = InputSecurityRunnable()

    # Step 2: Context Retrieval + Context Guardrail
    retrieval_subchain = retriever | context_filter

    def prepare_rag_inputs(inputs: Dict[str, Any]) -> Dict[str, Any]:
        docs: List[Document] = retrieval_subchain.invoke(inputs["question"])
        context_str = format_retrieved_documents(docs)
        return {
            "question": inputs["question"],
            "role": inputs["role"],
            "context": context_str,
            "docs": docs
        }

    # Step 3: Prompt Formatting + Safe Dual-Provider LLM Execution + Output Guardrail
    generation_subchain = (
        RunnableLambda(lambda x: {
            "question": x["question"],
            "context": x["context"]
        })
        | prompt_template
        | RunnableLambda(invoke_chat_model_safely)
        | StrOutputParser()
        | output_guard
    )

    full_chain = (
        input_guard
        | RunnableLambda(prepare_rag_inputs)
        | RunnablePassthrough.assign(
            answer=generation_subchain
        )
        | RunnableLambda(lambda x: {
            "answer": x["answer"],
            "sources": sorted(list({
                doc.metadata.get("filename")
                for doc in x.get("docs", [])
                if doc.metadata.get("filename")
            }))
        })
    )

    return full_chain
