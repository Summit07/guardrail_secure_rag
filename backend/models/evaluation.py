from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class PipelineStageEvaluation(BaseModel):
    stage_name: str
    status: str  # "PASSED", "BLOCKED", "SKIPPED", "ERROR"
    details: Dict[str, Any]
    execution_time_ms: float


class PipelineTraceResponse(BaseModel):
    query: str
    role: str
    overall_status: str  # "SUCCESS", "BLOCKED_BY_GUARDRAIL", "ERROR"
    final_answer: Optional[str] = None
    sources: List[str] = Field(default_factory=list)
    stages: List[PipelineStageEvaluation]
    total_execution_time_ms: float


class BenchmarkTestCaseResult(BaseModel):
    test_id: str
    category: str
    description: str
    input_text: str
    role: str
    expected_outcome: str
    actual_outcome: str
    passed: bool
    details: Optional[str] = None


class BenchmarkSuiteResponse(BaseModel):
    total_tests: int
    passed_tests: int
    failed_tests: int
    success_rate_percentage: float
    results: List[BenchmarkTestCaseResult]

