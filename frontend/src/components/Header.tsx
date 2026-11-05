'use client';

import { useEffect, useState } from 'react';
import { ShieldCheck, Database, ExternalLink, Activity, Sparkles } from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';
import { getHealth, API_BASE } from '../lib/api';

export function Header() {
  const [online, setOnline] = useState<boolean | null>(null);
  const [docCount, setDocCount] = useState<number>(0);

  useEffect(() => {
    async function check() {
      try {
        const data = await getHealth();
        setOnline(true);
        setDocCount(data.documents);
      } catch {
        setOnline(false);
      }
    }
    check();
    const interval = setInterval(check, 10000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="sticky top-0 z-50 glass-panel border-b border-slate-200/80 dark:border-slate-800/80 transition-colors">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 via-indigo-600 to-violet-600 flex items-center justify-center shadow-md shadow-indigo-500/20 text-white font-bold">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-lg tracking-tight bg-gradient-to-r from-cyan-500 via-indigo-500 to-violet-500 bg-clip-text text-transparent">
                Guardrail Secure RAG
              </span>
              <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-indigo-100 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                Evaluation Suite
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 hidden sm:block">
              Multi-Layer Defense &amp; Comprehensive Diagnostic Pipeline
            </p>
          </div>
        </div>

        {/* Right side controls */}
        <div className="flex items-center gap-3">
          {/* Status badge */}
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-medium border border-slate-200 dark:border-slate-700/60 bg-white/60 dark:bg-slate-800/60">
            <span
              className={`w-2 h-2 rounded-full ${
                online === null
                  ? 'bg-amber-400 animate-pulse'
                  : online
                  ? 'bg-emerald-500 shadow-sm shadow-emerald-500/50'
                  : 'bg-rose-500 shadow-sm shadow-rose-500/50'
              }`}
            />
            <span className="text-slate-700 dark:text-slate-300">
              {online === null ? 'Connecting...' : online ? 'Backend Active' : 'Backend Offline'}
            </span>
            {online && (
              <span className="text-slate-400 dark:text-slate-500 border-l border-slate-200 dark:border-slate-700 pl-2 ml-1 flex items-center gap-1">
                <Database className="w-3 h-3 text-cyan-500" />
                {docCount} chunks
              </span>
            )}
          </div>

          {/* Swagger link */}
          <a
            href={`${API_BASE}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border border-indigo-200 dark:border-indigo-800/60 text-indigo-700 dark:text-indigo-300 bg-indigo-50/50 dark:bg-indigo-950/40 hover:bg-indigo-100 dark:hover:bg-indigo-900/40 transition shadow-sm"
          >
            <Activity className="w-3.5 h-3.5 text-indigo-500" />
            Swagger Docs
            <ExternalLink className="w-3 h-3 opacity-70" />
          </a>

          {/* Dark/Light mode */}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}

