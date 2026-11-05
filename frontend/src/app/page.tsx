'use client';

import { useState } from 'react';
import { MessageSquare, Activity, Award, FolderKanban, ShieldAlert, Binary } from 'lucide-react';
import { RagChatTab } from '../components/RagChatTab';
import { PipelineTraceTab } from '../components/PipelineTraceTab';
import { BenchmarkTab } from '../components/BenchmarkTab';
import { DocumentsTab } from '../components/DocumentsTab';
import { GuardrailsTab } from '../components/GuardrailsTab';
import { RetrievalTab } from '../components/RetrievalTab';

const TABS = [
  { id: 'rag', label: 'RAG Assistant', icon: MessageSquare, description: 'End-to-End Guarded Querying' },
  { id: 'trace', label: 'Pipeline Diagnostic Trace', icon: Activity, description: 'Deep 7-Stage Execution X-Ray' },
  { id: 'benchmark', label: 'Benchmark Suite', icon: Award, description: 'Automated Accuracy Evaluation' },
  { id: 'documents', label: 'Document Ingestion', icon: FolderKanban, description: 'Chunking & ChromaDB Store' },
  { id: 'guardrails', label: 'Guardrails Sandbox', icon: ShieldAlert, description: 'Rules, Moderation & Audit Logs' },
  { id: 'retrieval', label: 'Retrieval & RBAC', icon: Binary, description: 'Vector Embeddings & Access Control' },
];

export default function Home() {
  const [activeTab, setActiveTab] = useState('rag');

  return (
    <div className="space-y-8">
      {/* Top Navigation Tabs */}
      <div className="p-2 rounded-2xl glass-panel flex items-center gap-1 overflow-x-auto no-scrollbar shadow-sm">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;

          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2.5 px-4 py-2.5 rounded-xl font-semibold text-xs tracking-tight transition-all whitespace-nowrap ${
                isActive
                  ? 'bg-gradient-to-r from-cyan-600 via-indigo-600 to-violet-600 text-white shadow-md shadow-indigo-500/25'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100/60 dark:hover:bg-slate-800/60'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab Panels */}
      <div>
        {activeTab === 'rag' && <RagChatTab />}
        {activeTab === 'trace' && <PipelineTraceTab />}
        {activeTab === 'benchmark' && <BenchmarkTab />}
        {activeTab === 'documents' && <DocumentsTab />}
        {activeTab === 'guardrails' && <GuardrailsTab />}
        {activeTab === 'retrieval' && <RetrievalTab />}
      </div>
    </div>
  );
}

