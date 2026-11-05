import type { Metadata } from 'next';
import './globals.css';
import { ThemeProvider } from '../components/ThemeProvider';
import { Header } from '../components/Header';

export const metadata: Metadata = {
  title: 'Secure RAG with Guardrails & Evaluation Suite',
  description: 'Interactive dashboard for evaluating multi-layered RAG security guardrails.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="antialiased selection:bg-indigo-500 selection:text-white min-h-screen flex flex-col">
        <ThemeProvider attribute="class" defaultTheme="dark" enableSystem>
          <Header />
          <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
            {children}
          </main>
          <footer className="py-6 border-t border-slate-200/80 dark:border-slate-800/80 text-center text-xs text-slate-500 dark:text-slate-400">
            Secure RAG with Multi-Layered Guardrails Evaluation System • Next.js 16 + FastAPI
          </footer>
        </ThemeProvider>
      </body>
    </html>
  );
}

