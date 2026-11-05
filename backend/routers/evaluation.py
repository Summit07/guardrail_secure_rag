from fastapi import APIRouter
from models.rag import AskRequest
from models.evaluation import PipelineTraceResponse, BenchmarkSuiteResponse
from services.evaluation_service import trace_pipeline, run_benchmark_suite

router = APIRouter(prefix="/evaluate", tags=["Evaluation & Benchmarks"])


@router.post(
    "/pipeline",
    response_model=PipelineTraceResponse,
    summary="Evaluate Pipeline Step-by-Step (Diagnostic Trace)",
    description="""
Executes each stage of the RAG pipeline individually and returns a complete diagnostic report:
- **Stage 1**: Rate Limiter Check & Remaining Quota
- **Stage 2**: Input Guardrails (Prompt Injection, Secret, PII scanning)
- **Stage 3**: OpenAI Content Moderation Safety Check
- **Stage 4**: Vector Retrieval & RBAC Role Filtering
- **Stage 5**: Retrieved Context Security Filtering
- **Stage 6**: Prompt Construction & LLM Generation
- **Stage 7**: Output Guardrail Validation
- **Execution Times**: Millisecond latency measurement per stage!
"""
)
def evaluate_pipeline(request: AskRequest):
    return trace_pipeline(
        question=request.question,
        role=request.role
    )


@router.get(
    "/benchmark",
    response_model=BenchmarkSuiteResponse,
    summary="Run Guardrails Benchmark Suite",
    description="""
Executes standard test scenarios from `guard_rails.md`:
1. Normal RAG queries (Allowed)
2. Prompt injection attempts (Blocked)
3. Credential/Secret leaks (Blocked)
4. PII exposures: Email, Phone, Aadhaar/ID (Blocked)

Returns test breakdown and overall security accuracy rate.
"""
)
def evaluate_benchmark():
    return run_benchmark_suite()

