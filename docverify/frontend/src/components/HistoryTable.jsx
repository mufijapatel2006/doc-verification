import React, { useState, useEffect } from 'react';
import {
  History,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Download,
  FileDown
} from 'lucide-react';

export default function HistoryTable({ refreshTrigger }) {
  const [history, setHistory] = useState([]);
  const [total, setTotal] = useState(0);
  const [limit] = useState(8);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastRefreshed, setLastRefreshed] = useState(null);

  const fetchHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/history?limit=${limit}&offset=${offset}&_t=${Date.now()}`, {
        cache: 'no-store',
        headers: {
          'Pragma': 'no-cache',
          'Cache-Control': 'no-cache'
        }
      });
      if (!res.ok) {
        throw new Error(`Server returned status HTTP ${res.status}`);
      }
      const data = await res.json();
      setHistory(data.items || []);
      setTotal(data.total || 0);
      setLastRefreshed(new Date().toLocaleTimeString());
    } catch (err) {
      console.error('Failed to fetch history:', err);
      setError(err.message || 'Could not load verification history');
    } finally {
      setLoading(false);
    }
  };

  // Fetch when offset changes or parent triggers refresh
  useEffect(() => {
    fetchHistory();
  }, [offset, refreshTrigger]);

  // Auto-refresh every 15 seconds so history is always current
  useEffect(() => {
    const timer = setInterval(() => {
      fetchHistory();
    }, 15000);
    return () => clearInterval(timer);
  }, [offset]);

  const handleManualRefresh = () => {
    if (offset !== 0) {
      setOffset(0);
    } else {
      fetchHistory();
    }
  };

  const totalPages = Math.ceil(total / limit) || 1;
  const currentPage = Math.floor(offset / limit) + 1;

  const handlePrev = () => {
    if (offset > 0) setOffset(Math.max(0, offset - limit));
  };

  const handleNext = () => {
    if (offset + limit < total) setOffset(offset + limit);
  };

  return (
    <div className="bg-slate-900/90 border border-slate-800/80 rounded-2xl p-6 shadow-xl backdrop-blur">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-2">
          <History className="w-5 h-5 text-blue-400" />
          <h2 className="text-lg font-semibold text-white">Verification History</h2>
          <span className="text-xs bg-slate-800 text-slate-400 font-mono px-2 py-0.5 rounded-full border border-slate-700/60">
            {total} records
          </span>
          {lastRefreshed && (
            <span className="hidden sm:inline text-[11px] text-slate-500 font-mono">
              &bull; Synced {lastRefreshed}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <a
            href="/api/reports/history.csv"
            download="docverify_audit_log.csv"
            className="text-xs bg-slate-800 hover:bg-slate-700 text-slate-200 hover:text-white border border-slate-700/80 px-2.5 py-1.5 rounded-lg flex items-center gap-1.5 transition shadow-sm"
            title="Export complete history as CSV"
          >
            <Download className="w-3.5 h-3.5 text-blue-400" />
            <span>Export CSV</span>
          </a>
          <button
            onClick={handleManualRefresh}
            disabled={loading}
            className="text-xs text-slate-400 hover:text-white flex items-center gap-1.5 transition px-2.5 py-1.5 rounded-lg hover:bg-slate-800 disabled:opacity-50"
            title="Refresh history table"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-blue-400' : ''}`} />
            <span>{loading ? 'Refreshing...' : 'Refresh'}</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-xs text-rose-300 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={handleManualRefresh} className="underline font-semibold hover:text-white">
            Retry
          </button>
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-slate-800">
        <table className="w-full text-left text-xs text-slate-300">
          <thead className="bg-slate-950/80 text-slate-400 uppercase font-mono text-[11px] border-b border-slate-800">
            <tr>
              <th className="py-3 px-4">Date & Time</th>
              <th className="py-3 px-4">Document Type</th>
              <th className="py-3 px-4">Confidence</th>
              <th className="py-3 px-4">Extracted ID</th>
              <th className="py-3 px-4">Format Status</th>
              <th className="py-3 px-4">Diagnostics</th>
              <th className="py-3 px-4 text-right">Certificate</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-sans">
            {loading && history.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-slate-500">
                  Loading verification history...
                </td>
              </tr>
            ) : history.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-slate-500">
                  No verification records found yet. Upload a document to record history.
                </td>
              </tr>
            ) : (
              history.map((item) => {
                const isSuspicious = item.format_valid && item.validation_reason?.toLowerCase().includes('suspicious');
                return (
                  <tr key={item.id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3 px-4 font-mono text-slate-400 whitespace-nowrap">
                      {item.processed_at
                        ? new Date(item.processed_at).toLocaleString(undefined, {
                            dateStyle: 'short',
                            timeStyle: 'short',
                          })
                        : '—'}
                    </td>
                    <td className="py-3 px-4 font-semibold text-white whitespace-nowrap">
                      {item.document_type || 'Unknown'}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className="font-mono bg-slate-800 text-slate-300 px-2 py-0.5 rounded">
                        {Math.round((item.confidence || 0) * 100)}%
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-300 whitespace-nowrap">
                      {item.id_number || <span className="text-slate-600 italic">None</span>}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      {isSuspicious ? (
                        <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-300 border border-amber-500/20 font-medium">
                          <AlertTriangle className="w-3 h-3 text-amber-400" />
                          Suspicious
                        </span>
                      ) : item.format_valid ? (
                        <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 font-medium">
                          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                          Valid
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full bg-rose-500/10 text-rose-300 border border-rose-500/20 font-medium">
                          <XCircle className="w-3 h-3 text-rose-400" />
                          Invalid
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-slate-400 max-w-xs truncate" title={item.validation_reason}>
                      {item.validation_reason || '—'}
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap">
                      <a
                        href={`/api/reports/certificate/${item.id}`}
                        download={`verification_certificate_${item.id}.pdf`}
                        className="inline-flex items-center gap-1 text-[11px] px-2 py-1 rounded bg-slate-800 hover:bg-blue-600 text-slate-300 hover:text-white border border-slate-700/80 hover:border-blue-500 transition cursor-pointer"
                        title="Download Official PDF Certificate"
                      >
                        <FileDown className="w-3 h-3 text-blue-400" />
                        <span>PDF</span>
                      </a>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination Bar */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-800/80 text-xs text-slate-400">
          <div>
            Showing <span className="font-mono text-slate-200">{offset + 1}</span> to{' '}
            <span className="font-mono text-slate-200">{Math.min(total, offset + limit)}</span> of{' '}
            <span className="font-mono text-slate-200">{total}</span>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={handlePrev}
              disabled={offset === 0 || loading}
              className="p-1.5 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 disabled:opacity-40 disabled:cursor-not-allowed transition"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="font-mono px-2">
              Page {currentPage} of {totalPages}
            </span>
            <button
              onClick={handleNext}
              disabled={offset + limit >= total || loading}
              className="p-1.5 rounded-lg border border-slate-700 bg-slate-800 hover:bg-slate-700 disabled:opacity-40 disabled:cursor-not-allowed transition"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
