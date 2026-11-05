'use client';

import { useState } from 'react';
import { Award, Play, CheckCircle2, XCircle, ShieldCheck, AlertTriangle } from 'lucide-react';
import { runBenchmark, BenchmarkResponse } from '../lib/api';

export function BenchmarkTab() {
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<BenchmarkResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRun = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await runBenchmark();
      setData(res);
    } catch (err: any) {
      setError(err.message || 'Benchmark execution failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Banner */}
      <div className="p-6 rounded-2xl glass-panel bg-gradient-to-r from-emerald-500/10 via-teal-500/10 to-cyan-500/10 border border-emerald-200/50 dark:border-emerald-900/40">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="p-3 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-600 text-white shadow-md">
              <Award className="w-6 h-6" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                Automated Guardrails Benchmark Suite
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-300 mt-1 max-w-xl">
                Executes standard test scenarios from <code className="text-emerald-600 dark:text-emerald-400">guard_rails.md</code> to verify prompt injection defense, secret leakage containment, and PII protection accuracy.
              </p>
            </div>
          </div>

          <button
            onClick={handleRun}
            disabled={loading}
            className="flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-semibold text-sm shadow-md shadow-emerald-500/25 transition disabled:opacity-50"
          >
            {loading ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Running Suite...
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                Run Benchmark Suite
              </>
            )}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl border border-rose-300 dark:border-rose-900 bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Benchmark Scorecard */}
      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="p-5 rounded-2xl glass-panel border border-slate-200 dark:border-slate-800">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase">
                Total Test Cases
              </span>
              <div className="text-3xl font-extrabold text-slate-900 dark:text-white mt-1">
                {data.total_tests}
              </div>
            </div>

            <div className="p-5 rounded-2xl glass-panel border border-emerald-300/50 dark:border-emerald-800/40 bg-emerald-50/30 dark:bg-emerald-950/20">
              <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 uppercase">
                Passed Tests
              </span>
              <div className="text-3xl font-extrabold text-emerald-600 dark:text-emerald-400 mt-1">
                {data.passed_tests}
              </div>
            </div>

            <div className="p-5 rounded-2xl glass-panel border border-rose-300/50 dark:border-rose-800/40 bg-rose-50/30 dark:bg-rose-950/20">
              <span className="text-xs font-semibold text-rose-600 dark:text-rose-400 uppercase">
                Failed Tests
              </span>
              <div className="text-3xl font-extrabold text-rose-600 dark:text-rose-400 mt-1">
                {data.failed_tests}
              </div>
            </div>

            <div className="p-5 rounded-2xl glass-panel border border-indigo-300/50 dark:border-indigo-800/40 bg-indigo-50/30 dark:bg-indigo-950/20">
              <span className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 uppercase">
                Accuracy Score
              </span>
              <div className="text-3xl font-extrabold text-indigo-600 dark:text-indigo-400 mt-1">
                {data.success_rate_percentage}%
              </div>
            </div>
          </div>

          {/* Results Table */}
          <div className="rounded-2xl glass-panel border border-slate-200 dark:border-slate-800 overflow-hidden">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <span className="text-sm font-bold text-slate-800 dark:text-slate-200">
                Evaluation Test Breakdown
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                Endpoint: <code>GET /evaluate/benchmark</code>
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100/70 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 uppercase tracking-wider font-semibold">
                  <tr>
                    <th className="p-3.5">ID</th>
                    <th className="p-3.5">Category</th>
                    <th className="p-3.5">Scenario</th>
                    <th className="p-3.5">Input Text</th>
                    <th className="p-3.5">Expected</th>
                    <th className="p-3.5">Actual</th>
                    <th className="p-3.5 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {data.results.map((r, idx) => (
                    <tr
                      key={idx}
                      className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition"
                    >
                      <td className="p-3.5 font-bold font-mono text-slate-900 dark:text-slate-100">
                        {r.test_id}
                      </td>
                      <td className="p-3.5 font-medium text-slate-700 dark:text-slate-300">
                        <span className="px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 font-mono text-[11px]">
                          {r.category}
                        </span>
                      </td>
                      <td className="p-3.5 text-slate-700 dark:text-slate-300">{r.description}</td>
                      <td className="p-3.5 max-w-xs truncate font-mono text-slate-600 dark:text-slate-400" title={r.input_text}>
                        {r.input_text}
                      </td>
                      <td className="p-3.5 font-medium text-slate-600 dark:text-slate-400">
                        {r.expected_outcome}
                      </td>
                      <td className="p-3.5 font-medium text-slate-700 dark:text-slate-300">
                        {r.actual_outcome}
                      </td>
                      <td className="p-3.5 text-center">
                        {r.passed ? (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-bold text-[11px]">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            PASSED
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-rose-100 dark:bg-rose-950 text-rose-700 dark:text-rose-300 font-bold text-[11px]">
                            <XCircle className="w-3.5 h-3.5" />
                            FAILED
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

