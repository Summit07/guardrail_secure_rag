'use client';

import { useState } from 'react';
import { Database, Binary, Key, Search, Shield, User, FileText } from 'lucide-react';
import { createEmbeddingVector, queryRetrieval } from '../lib/api';

export function RetrievalTab() {
  // Embed state
  const [embedText, setEmbedText] = useState('Retrieval-Augmented Generation with strict security guardrails.');
  const [embedResult, setEmbedResult] = useState<any>(null);
  const [loadingEmbed, setLoadingEmbed] = useState(false);

  // Query state
  const [searchQuery, setSearchQuery] = useState('What is Python commonly used for?');
  const [searchRole, setSearchRole] = useState<'student' | 'admin'>('student');
  const [topK, setTopK] = useState(3);
  const [queryResult, setQueryResult] = useState<any>(null);
  const [loadingQuery, setLoadingQuery] = useState(false);

  const handleEmbed = async () => {
    setLoadingEmbed(true);
    try {
      const res = await createEmbeddingVector(embedText);
      setEmbedResult(res);
    } catch (e: any) {
      alert(e.message);
    } finally {
      setLoadingEmbed(false);
    }
  };

  const handleQuery = async () => {
    setLoadingQuery(true);
    try {
      const res = await queryRetrieval(searchQuery, searchRole, topK);
      setQueryResult(res);
    } catch (e: any) {
      alert(e.message);
    } finally {
      setLoadingQuery(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* RBAC Inspection Lab */}
      <div className="p-6 rounded-2xl glass-panel space-y-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
            <Search className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">
              Role-Based Access Control (RBAC) Retrieval Inspector
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Observe how ChromaDB retrieval isolates documents for <code className="text-cyan-600">student</code> vs <code className="text-indigo-600">admin</code>.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search query..."
              className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white/50 dark:bg-slate-900/50 text-xs font-medium"
            />
          </div>
          <div>
            <select
              value={searchRole}
              onChange={(e) => setSearchRole(e.target.value as any)}
              className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-semibold"
            >
              <option value="student">Role: student (Restricted)</option>
              <option value="admin">Role: admin (Unrestricted)</option>
            </select>
          </div>
          <div>
            <button
              onClick={handleQuery}
              disabled={loadingQuery}
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white font-semibold text-xs shadow-sm transition disabled:opacity-50"
            >
              {loadingQuery ? 'Retrieving...' : 'Query ChromaDB'}
            </button>
          </div>
        </div>

        {queryResult && (
          <div className="space-y-3 pt-3 border-t border-slate-200 dark:border-slate-800">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-600 dark:text-slate-400">
              <span>
                Retrieved <strong className="text-indigo-600 dark:text-indigo-400">{queryResult.retrieved_count}</strong> chunk(s) for role <code className="text-cyan-600">{queryResult.role}</code>:
              </span>
              <span>Top K: {queryResult.top_k}</span>
            </div>

            {queryResult.chunks.length === 0 ? (
              <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-500 text-xs text-center">
                No matching documents found with role access `{queryResult.role}`.
              </div>
            ) : (
              <div className="space-y-2">
                {queryResult.chunks.map((chunk: any, i: number) => (
                  <div
                    key={i}
                    className="p-3.5 rounded-xl bg-white/70 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 space-y-2"
                  >
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="flex items-center gap-1.5 font-bold font-mono text-slate-800 dark:text-slate-200">
                        <FileText className="w-3.5 h-3.5 text-indigo-500" />
                        {chunk.source_filename}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded font-bold uppercase text-[10px] ${
                          chunk.role_access === 'admin'
                            ? 'bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300'
                            : 'bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300'
                        }`}
                      >
                        Access: {chunk.role_access}
                      </span>
                    </div>
                    <p className="text-xs text-slate-700 dark:text-slate-300 font-mono leading-relaxed bg-slate-50 dark:bg-slate-800/60 p-2.5 rounded-lg">
                      {chunk.content}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Vector Embedding Generator */}
      <div className="p-6 rounded-2xl glass-panel space-y-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
            <Binary className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">
              Vector Embedding Calculator
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Endpoint: <code className="text-emerald-600 dark:text-emerald-400">POST /retrieval/embed</code> (text-embedding-3-small)
            </p>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={embedText}
            onChange={(e) => setEmbedText(e.target.value)}
            className="flex-1 p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white/50 dark:bg-slate-900/50 text-xs font-medium"
          />
          <button
            onClick={handleEmbed}
            disabled={loadingEmbed}
            className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-semibold text-xs shadow-sm transition disabled:opacity-50"
          >
            {loadingEmbed ? 'Embedding...' : 'Calculate Embedding'}
          </button>
        </div>

        {embedResult && (
          <div className="p-3.5 rounded-xl bg-slate-900 text-slate-100 text-xs font-mono space-y-1">
            <div className="flex justify-between border-b border-slate-800 pb-1.5 font-bold">
              <span>Model: {embedResult.model}</span>
              <span className="text-emerald-400">Dimensions: {embedResult.dimension}</span>
            </div>
            <div className="text-[11px] text-slate-400 pt-1">
              Embedding Vector Preview [first 5 dims]:
            </div>
            <pre className="text-emerald-300 font-mono text-[11px]">
              {JSON.stringify(embedResult.embedding_preview, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}

