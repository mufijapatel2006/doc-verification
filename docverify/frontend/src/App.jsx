import React, { useState, useEffect } from 'react';
import { ShieldCheck, AlertCircle, ShieldAlert, CheckCircle2, Server, ExternalLink, Cpu } from 'lucide-react';
import UploadZone from './components/UploadZone';
import ResultsPanel from './components/ResultsPanel';
import HistoryTable from './components/HistoryTable';

export default function App() {
  const [currentResult, setCurrentResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);
  const [backendOnline, setBackendOnline] = useState(null);
  const [historyTrigger, setHistoryTrigger] = useState(0);

  // Check backend health on load
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const res = await fetch('/api/health');
        if (res.ok) {
          const data = await res.json();
          setBackendOnline(data.status === 'ok');
        } else {
          setBackendOnline(false);
        }
      } catch {
        setBackendOnline(false);
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const handleVerificationComplete = (data) => {
    setCurrentResult(data);
    setErrorMessage(null);
    setHistoryTrigger((prev) => prev + 1);
  };

  const handleError = (msg) => {
    setErrorMessage(msg);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      {/* Top Persistent Disclaimer Banner */}
      <div className="bg-amber-500/10 border-b border-amber-500/20 text-amber-200 py-2.5 px-4 text-xs font-medium flex items-center justify-center gap-2 text-center">
        <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0" />
        <span>
          <strong>Notice:</strong> Demo tool — format validation only, not connected to any government database, trained on synthetic sample documents.
        </span>
      </div>

      {/* Main Navbar / Header */}
      <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center text-white shadow-lg shadow-blue-500/20">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold text-white tracking-tight">DocVerify</h1>
                <span className="text-[10px] font-mono uppercase bg-blue-500/20 text-blue-300 border border-blue-500/30 px-2 py-0.5 rounded-full font-semibold">
                  ML + OCR
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Automated Identity Document Classification & Format Validation
              </p>
            </div>
          </div>

          {/* Backend Status Indicator */}
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 text-xs font-mono bg-slate-900 px-3 py-1.5 rounded-xl border border-slate-800">
              <span
                className={`w-2 h-2 rounded-full ${
                  backendOnline === true
                    ? 'bg-emerald-400 animate-pulse'
                    : backendOnline === false
                    ? 'bg-rose-500'
                    : 'bg-amber-400'
                }`}
              ></span>
              <span className="text-slate-400">
                {backendOnline === true
                  ? 'API Online (Port 8000)'
                  : backendOnline === false
                  ? 'API Offline'
                  : 'Connecting...'}
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Error Alert */}
        {errorMessage && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 flex items-start gap-3 shadow-lg animate-fadeIn">
            <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
            <div className="flex-1 text-sm">
              <p className="font-semibold text-rose-300">Verification Alert</p>
              <p className="mt-0.5 text-xs text-rose-200/90 whitespace-pre-wrap">{errorMessage}</p>
            </div>
            <button
              onClick={() => setErrorMessage(null)}
              className="text-xs text-rose-400 hover:text-white px-2 py-1 rounded hover:bg-rose-500/20 transition"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Top Grid: UploadZone & ResultsPanel */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-stretch">
          <UploadZone
            onVerificationComplete={handleVerificationComplete}
            isLoading={isLoading}
            setIsLoading={setIsLoading}
            onError={handleError}
          />
          <ResultsPanel result={currentResult} />
        </div>

        {/* Feature Highlights Banner */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 flex items-start space-x-3">
            <Cpu className="w-5 h-5 text-blue-400 mt-0.5 shrink-0" />
            <div>
              <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider font-mono">
                Supervised Random Forest
              </h4>
              <p className="text-xs text-slate-400 mt-1">
                Trained on 12-dimensional feature vector combining keyword matching, regex triggers, and layout metadata.
              </p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 flex items-start space-x-3">
            <ShieldCheck className="w-5 h-5 text-emerald-400 mt-0.5 shrink-0" />
            <div>
              <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider font-mono">
                Multi-Document Support
              </h4>
              <p className="text-xs text-slate-400 mt-1">
                Accurately classifies Aadhaar Cards, PAN Cards, Passports, Driving Licenses, or flags Unknown documents.
              </p>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80 flex items-start space-x-3">
            <AlertCircle className="w-5 h-5 text-amber-400 mt-0.5 shrink-0" />
            <div>
              <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider font-mono">
                Intelligent Validation
              </h4>
              <p className="text-xs text-slate-400 mt-1">
                Applies exact government format rules, entity code checks, repeated digit flags, and diagnostic reasons.
              </p>
            </div>
          </div>
        </div>

        {/* Bottom Section: History Table */}
        <HistoryTable refreshTrigger={historyTrigger} />
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950 py-6 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>DocVerify &copy; 2026 — Automated Identity Document Verification</span>
          <span className="font-mono text-[11px] text-slate-600">
            FastAPI &bull; scikit-learn &bull; Tesseract OCR &bull; SQLite &bull; React Vite
          </span>
        </div>
      </footer>
    </div>
  );
}
