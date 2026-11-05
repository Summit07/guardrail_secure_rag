export const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

async function fetchJson<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const res = await fetch(url, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errorDetail = res.statusText;
    try {
      const errData = await res.json();
      errorDetail = errData.detail || JSON.stringify(errData);
    } catch {
      // fallback
    }
    throw new Error(errorDetail);
  }

  return res.json();
}

// ----------------------------------------------------
// System & Health
// ----------------------------------------------------
export async function getHealth() {
  return fetchJson<{ status: string; application: string; documents: number }>('/health');
}

export async function getSystemInfo() {
  return fetchJson<{
    application: string;
    llm_model: string;
    embedding_model: string;
    documents_indexed_count: number;
    paths: { chroma_dir: string; document_dir: string; log_file: string };
  }>('/api/v1/system-info');
}

// ----------------------------------------------------
// RAG Pipeline
// ----------------------------------------------------
export async function askQuestion(question: string, role: string = 'student') {
  return fetchJson<{ answer: string; sources: string[] }>('/ask', {
    method: 'POST',
    body: JSON.stringify({ question, role }),
  });
}

// ----------------------------------------------------
// Evaluation & Trace
// ----------------------------------------------------
export interface StageEvaluation {
  stage_name: string;
  status: string;
  details: Record<string, any>;
  execution_time_ms: number;
}

export interface PipelineTraceResult {
  query: string;
  role: string;
  overall_status: string;
  final_answer?: string;
  sources: string[];
  stages: StageEvaluation[];
  total_execution_time_ms: number;
}

export async function tracePipeline(question: string, role: string = 'student') {
  return fetchJson<PipelineTraceResult>('/evaluate/pipeline', {
    method: 'POST',
    body: JSON.stringify({ question, role }),
  });
}

export interface BenchmarkResultItem {
  test_id: string;
  category: string;
  description: string;
  input_text: string;
  role: string;
  expected_outcome: string;
  actual_outcome: string;
  passed: boolean;
  details?: string;
}

export interface BenchmarkResponse {
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  success_rate_percentage: number;
  results: BenchmarkResultItem[];
}

export async function runBenchmark() {
  return fetchJson<BenchmarkResponse>('/evaluate/benchmark');
}

// ----------------------------------------------------
// Document Management & Ingestion
// ----------------------------------------------------
export async function ingestDocumentFile(file: File, role: string = 'student') {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/ingest?role=${encodeURIComponent(role)}`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    let errorDetail = res.statusText;
    try {
      const errData = await res.json();
      errorDetail = errData.detail || JSON.stringify(errData);
    } catch {}
    throw new Error(errorDetail);
  }

  return res.json() as Promise<{
    message: string;
    filename: string;
    role: string;
    chunks: number;
  }>;
}

export async function extractTextPreview(file: File) {
  const formData = new FormData();
  formData.append('file', file);

  const res = await fetch(`${API_BASE}/documents/extract-text`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Extraction failed');
  }

  return res.json() as Promise<{
    filename: string;
    character_count: number;
    content_preview: string;
    full_text: string;
  }>;
}

export async function evaluateChunking(text: string, chunk_size: number = 1000, overlap: number = 150) {
  return fetchJson<{
    original_length: number;
    chunks_count: number;
    chunks: string[];
  }>('/documents/chunk-text', {
    method: 'POST',
    body: JSON.stringify({ text, chunk_size, overlap }),
  });
}

export async function scanDocumentText(text: string) {
  return fetchJson<{
    safe: boolean;
    message: string;
    prompt_injection_findings: string[];
    secret_findings: string[];
  }>(`/documents/scan?text=${encodeURIComponent(text)}`, {
    method: 'POST',
  });
}

export async function getIndexedDocuments() {
  return fetchJson<{
    total_chunks: number;
    unique_documents_count: number;
    documents: Array<{ filename: string; roles: string[]; chunk_count: number }>;
  }>('/documents');
}

export async function deleteDocument(filename: string) {
  return fetchJson<{ message: string }>(`/documents/${encodeURIComponent(filename)}`, {
    method: 'DELETE',
  });
}

export async function purgeDocuments() {
  return fetchJson<{ message: string }>('/documents?confirm=true', {
    method: 'DELETE',
  });
}

// ----------------------------------------------------
// Guardrails & Security Controls
// ----------------------------------------------------
export async function checkInputSecurity(text: string) {
  return fetchJson<{
    is_safe: boolean;
    status: string;
    prompt_injection_findings: string[];
    secret_findings: string[];
    pii_findings: string[];
    action_taken: string;
  }>('/guardrails/check-input', {
    method: 'POST',
    body: JSON.stringify({ text }),
  });
}

export async function checkModeration(text: string) {
  return fetchJson<{
    is_safe: boolean;
    flagged: boolean;
    details?: string;
  }>('/guardrails/moderation', {
    method: 'POST',
    body: JSON.stringify({ text }),
  });
}

export async function validateOutput(answer: string) {
  return fetchJson<{
    is_safe: boolean;
    secret_findings: string[];
    pii_findings: string[];
    prompt_leakage_findings: string[];
    sanitized_answer: string;
    rejection_reason?: string;
  }>('/guardrails/validate-output', {
    method: 'POST',
    body: JSON.stringify({ answer }),
  });
}

export async function getSecurityPatterns() {
  return fetchJson<{
    prompt_injection_patterns: string[];
    secret_patterns: string[];
    pii_patterns: string[];
    output_leakage_patterns: string[];
  }>('/guardrails/patterns');
}

export async function getSecurityLogs(limit: number = 50, filter?: string) {
  const q = filter ? `&event_filter=${encodeURIComponent(filter)}` : '';
  return fetchJson<Array<{
    timestamp: string;
    event: string;
    details: string;
    raw: string;
  }>>(`/guardrails/logs?limit=${limit}${q}`);
}

export async function clearSecurityLogs() {
  return fetchJson<{ message: string }>('/guardrails/logs', {
    method: 'DELETE',
  });
}

export async function getRateLimitStatus(clientId: string = 'student') {
  return fetchJson<{
    client_id: string;
    active_requests_in_window: number;
    max_allowed: number;
    time_window_seconds: number;
    remaining_requests: number;
  }>(`/guardrails/rate-limit-status?client_id=${encodeURIComponent(clientId)}`);
}

export async function resetRateLimit(clientId?: string) {
  const q = clientId ? `?client_id=${encodeURIComponent(clientId)}` : '';
  return fetchJson<{ message: string }>(`/guardrails/rate-limit-reset${q}`, {
    method: 'POST',
  });
}

// ----------------------------------------------------
// Embeddings & Retrieval (RBAC)
// ----------------------------------------------------
export async function createEmbeddingVector(text: string) {
  return fetchJson<{
    model: string;
    dimension: number;
    embedding_preview: number[];
  }>('/retrieval/embed', {
    method: 'POST',
    body: JSON.stringify({ text }),
  });
}

export async function queryRetrieval(question: string, role: string = 'student', top_k: number = 5) {
  return fetchJson<{
    query: string;
    role: string;
    top_k: number;
    retrieved_count: number;
    chunks: Array<{
      chunk_index: number;
      content: string;
      metadata: Record<string, any>;
      source_filename: string;
      role_access: string;
    }>;
  }>('/retrieval/query', {
    method: 'POST',
    body: JSON.stringify({ question, role, top_k }),
  });
}
