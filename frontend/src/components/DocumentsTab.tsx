'use client';

import { useState, useEffect } from 'react';
import { UploadCloud, FileText, Trash2, RefreshCw, Scissors, ShieldCheck, Database, Layers } from 'lucide-react';
import {
  ingestDocumentFile,
  getIndexedDocuments,
  deleteDocument,
  purgeDocuments,
  extractTextPreview,
  evaluateChunking,
  scanDocumentText
} from '../lib/api';

export function DocumentsTab() {
  const [documents, setDocuments] = useState<Array<{ filename: string; roles: string[]; chunk_count: number }>>([]);
  const [totalChunks, setTotalChunks] = useState(0);
  const [loadingDocs, setLoadingDocs] = useState(false);

  // Ingestion state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [ingestRole, setIngestRole] = useState<'student' | 'admin'>('student');
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  // Extraction preview state
  const [extracting, setExtracting] = useState(false);
  const [extractedPreview, setExtractedPreview] = useState<string | null>(null);

  // Chunk tester state
  const [chunkText, setChunkText] = useState('Retrieval-Augmented Generation (RAG) is an AI framework that retrieves factual documents from an external vector store to augment LLM generation.');
  const [chunkSize, setChunkSize] = useState(100);
  const [overlap, setOverlap] = useState(20);
  const [chunkResult, setChunkResult] = useState<string[]>([]);

  // Document security test state
  const [scanInput, setScanInput] = useState('Confidential notes: sk-abcdef1234567890abcdef1234567890');
  const [scanResult, setScanResult] = useState<{ safe: boolean; message: string } | null>(null);

  const fetchDocs = async () => {
    setLoadingDocs(true);
    try {
      const data = await getIndexedDocuments();
      setDocuments(data.documents);
      setTotalChunks(data.total_chunks);
    } catch {
      // ignore
    } finally {
      setLoadingDocs(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
      setUploadResult(null);
      setUploadError(null);
      setExtractedPreview(null);
    }
  };

  const handleIngest = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setUploadResult(null);
    setUploadError(null);
    try {
      const res = await ingestDocumentFile(selectedFile, ingestRole);
      setUploadResult(`Successfully ingested ${res.filename} (${res.chunks} chunks stored for role: ${res.role})`);
      setSelectedFile(null);
      fetchDocs();
    } catch (err: any) {
      setUploadError(err.message || 'Ingestion failed');
    } finally {
      setUploading(false);
    }
  };

  const handleExtractPreview = async () => {
    if (!selectedFile) return;
    setExtracting(true);
    try {
      const res = await extractTextPreview(selectedFile);
      setExtractedPreview(`Extracted ${res.character_count} chars:\n\n${res.content_preview}`);
    } catch (err: any) {
      setUploadError(err.message || 'Preview extraction failed');
    } finally {
      setExtracting(false);
    }
  };

  const handleDelete = async (filename: string) => {
    if (!confirm(`Delete all chunks for ${filename}?`)) return;
    try {
      await deleteDocument(filename);
      fetchDocs();
    } catch (err: any) {
      alert(err.message || 'Delete failed');
    }
  };

  const handlePurge = async () => {
    if (!confirm('Are you sure you want to clear ALL documents from ChromaDB?')) return;
    try {
      await purgeDocuments();
      fetchDocs();
    } catch (err: any) {
      alert(err.message || 'Purge failed');
    }
  };

  const handleTestChunk = async () => {
    try {
      const res = await evaluateChunking(chunkText, chunkSize, overlap);
      setChunkResult(res.chunks);
    } catch (err: any) {
      alert(err.message || 'Chunking failed');
    }
  };

  const handleScanText = async () => {
    try {
      const res = await scanDocumentText(scanInput);
      setScanResult(res);
    } catch (err: any) {
      alert(err.message || 'Scan failed');
    }
  };

  return (
    <div className="space-y-6">
      {/* Upload and Ingest Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="p-6 rounded-2xl glass-panel space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
              <UploadCloud className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                Ingest Document with Guardrails
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Supports PDF &amp; TXT (Scanned before embedding &amp; ChromaDB storage)
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <div className="border-2 border-dashed border-slate-300 dark:border-slate-700/80 rounded-2xl p-6 text-center hover:border-indigo-400 transition bg-white/40 dark:bg-slate-900/40">
              <input
                type="file"
                accept=".pdf,.txt"
                onChange={handleFileChange}
                className="hidden"
                id="doc-upload"
              />
              <label
                htmlFor="doc-upload"
                className="cursor-pointer flex flex-col items-center justify-center space-y-2"
              >
                <FileText className="w-8 h-8 text-indigo-500 opacity-80" />
                <span className="text-sm font-semibold text-slate-700 dark:text-slate-300">
                  {selectedFile ? selectedFile.name : 'Select PDF or TXT file'}
                </span>
                <span className="text-xs text-slate-500">Max size 10MB</span>
              </label>
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs">
                <span className="font-semibold text-slate-700 dark:text-slate-300">Target Role:</span>
                <select
                  value={ingestRole}
                  onChange={(e) => setIngestRole(e.target.value as any)}
                  className="px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs font-semibold"
                >
                  <option value="student">student</option>
                  <option value="admin">admin</option>
                </select>
              </div>

              <div className="flex gap-2">
                {selectedFile && (
                  <button
                    onClick={handleExtractPreview}
                    disabled={extracting}
                    className="px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold transition"
                  >
                    {extracting ? 'Extracting...' : 'Preview Text'}
                  </button>
                )}
                <button
                  onClick={handleIngest}
                  disabled={uploading || !selectedFile}
                  className="px-4 py-1.5 rounded-xl bg-gradient-to-r from-cyan-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 text-white font-semibold text-xs shadow-md shadow-indigo-500/20 disabled:opacity-50 transition"
                >
                  {uploading ? 'Ingesting...' : 'Ingest Document'}
                </button>
              </div>
            </div>

            {uploadResult && (
              <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-300 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200 text-xs font-medium">
                {uploadResult}
              </div>
            )}

            {uploadError && (
              <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-300 dark:border-rose-800 text-rose-800 dark:text-rose-200 text-xs font-medium">
                Blocked: {uploadError}
              </div>
            )}

            {extractedPreview && (
              <div className="p-3 rounded-xl bg-slate-900 text-slate-100 text-xs font-mono max-h-36 overflow-y-auto whitespace-pre-wrap">
                {extractedPreview}
              </div>
            )}
          </div>
        </div>

        {/* Interactive Chunking Lab */}
        <div className="p-6 rounded-2xl glass-panel space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-violet-500/10 text-violet-600 dark:text-violet-400">
              <Scissors className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                Text Chunking Simulator
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Interactive tool for <code className="text-violet-600 dark:text-violet-400">POST /documents/chunk-text</code>
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <textarea
              value={chunkText}
              onChange={(e) => setChunkText(e.target.value)}
              rows={2}
              className="w-full p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white/50 dark:bg-slate-900/50 text-xs font-medium"
            />

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="font-semibold text-slate-600 dark:text-slate-400">
                  Chunk Size: {chunkSize}
                </label>
                <input
                  type="range"
                  min="50"
                  max="500"
                  step="10"
                  value={chunkSize}
                  onChange={(e) => setChunkSize(Number(e.target.value))}
                  className="w-full accent-indigo-600"
                />
              </div>
              <div>
                <label className="font-semibold text-slate-600 dark:text-slate-400">
                  Overlap: {overlap}
                </label>
                <input
                  type="range"
                  min="0"
                  max="100"
                  step="5"
                  value={overlap}
                  onChange={(e) => setOverlap(Number(e.target.value))}
                  className="w-full accent-indigo-600"
                />
              </div>
            </div>

            <button
              onClick={handleTestChunk}
              className="w-full py-2 rounded-xl bg-violet-600 hover:bg-violet-500 text-white font-semibold text-xs transition shadow-sm"
            >
              Split Into Chunks
            </button>

            {chunkResult.length > 0 && (
              <div className="space-y-2 max-h-44 overflow-y-auto">
                <span className="text-[11px] font-bold uppercase text-slate-500">
                  Produced {chunkResult.length} Chunks:
                </span>
                {chunkResult.map((c, i) => (
                  <div key={i} className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-[11px] font-mono text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                    <span className="text-violet-600 dark:text-violet-400 font-bold mr-2">[{i}]:</span>
                    {c}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Indexed Documents Table */}
      <div className="rounded-2xl glass-panel border border-slate-200 dark:border-slate-800 overflow-hidden">
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Database className="w-4 h-4 text-cyan-500" />
            <span className="text-sm font-bold text-slate-800 dark:text-slate-200">
              ChromaDB Indexed Documents ({documents.length} files, {totalChunks} chunks)
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={fetchDocs}
              disabled={loadingDocs}
              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
              title="Refresh"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingDocs ? 'animate-spin' : ''}`} />
            </button>
            {documents.length > 0 && (
              <button
                onClick={handlePurge}
                className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-rose-50 dark:bg-rose-950/60 text-rose-600 dark:text-rose-400 border border-rose-200 dark:border-rose-900 hover:bg-rose-100"
              >
                Clear All
              </button>
            )}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100/70 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 uppercase font-semibold">
              <tr>
                <th className="p-3.5">Document Filename</th>
                <th className="p-3.5">Authorized Roles</th>
                <th className="p-3.5">Chunk Count</th>
                <th className="p-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {documents.length === 0 ? (
                <tr>
                  <td colSpan={4} className="p-6 text-center text-slate-500">
                    No documents indexed yet. Ingest a document above to get started.
                  </td>
                </tr>
              ) : (
                documents.map((doc, idx) => (
                  <tr key={idx} className="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition">
                    <td className="p-3.5 font-bold font-mono text-slate-900 dark:text-slate-100">
                      {doc.filename}
                    </td>
                    <td className="p-3.5">
                      <div className="flex gap-1.5">
                        {doc.roles.map((r, i) => (
                          <span
                            key={i}
                            className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                              r === 'admin'
                                ? 'bg-purple-100 dark:bg-purple-950 text-purple-700 dark:text-purple-300'
                                : 'bg-blue-100 dark:bg-blue-950 text-blue-700 dark:text-blue-300'
                            }`}
                          >
                            {r}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="p-3.5 font-semibold text-slate-700 dark:text-slate-300">
                      {doc.chunk_count} chunks
                    </td>
                    <td className="p-3.5 text-right">
                      <button
                        onClick={() => handleDelete(doc.filename)}
                        className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950 transition"
                        title="Delete document"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

