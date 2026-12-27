import React, { useState } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Copy,
  Check,
  ShieldCheck,
  Calendar,
  User,
  CreditCard,
  Clock,
  Info,
  FileDown
} from 'lucide-react';

export default function ResultsPanel({ result }) {
  const [copiedField, setCopiedField] = useState(null);

  if (!result) {
    return (
      <div className="bg-slate-900/60 border border-slate-800/80 rounded-2xl p-8 flex flex-col items-center justify-center text-center h-full min-h-[350px]">
        <div className="w-16 h-16 rounded-2xl bg-slate-800/60 border border-slate-700/50 flex items-center justify-center text-slate-500 mb-4 shadow-inner">
          <ShieldCheck className="w-8 h-8" />
        </div>
        <h3 className="text-base font-medium text-slate-300">No Verification Result</h3>
        <p className="text-xs text-slate-500 max-w-sm mt-1">
          Upload an identity document or select a 1-click test sample to view automated classification, OCR extraction, and format validation.
        </p>
      </div>
    );
  }

  const {
    document_type,
    confidence,
    extracted_fields,
    format_valid,
    validation_reason,
    processed_at
  } = result;

  const isSuspicious = format_valid && validation_reason?.toLowerCase().includes('suspicious');
  const confidencePercent = Math.min(100, Math.round((confidence || 0) * 100));

  const copyToClipboard = (text, fieldName) => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  const formattedDate = processed_at
    ? new Date(processed_at).toLocaleString(undefined, {
        dateStyle: 'medium',
        timeStyle: 'medium',
      })
    : 'Just now';

  return (
    <div className="bg-slate-900/90 border border-slate-800/80 rounded-2xl p-6 shadow-xl backdrop-blur flex flex-col justify-between">
      <div>
        {/* Header with Classification Badge and Status Badge */}
        <div className="flex flex-wrap items-center justify-between gap-3 pb-5 border-b border-slate-800">
          <div>
            <span className="text-xs font-mono uppercase tracking-wider text-slate-400">Detected Document</span>
            <div className="flex items-center gap-3 mt-1">
              <h2 className="text-2xl font-bold text-white tracking-tight">
                {document_type || 'Unknown'}
              </h2>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/20">
                {confidencePercent}% Match
              </span>
            </div>
          </div>

          {/* Validation Status Badge & PDF Download Action */}
          <div className="flex items-center gap-2">
            {isSuspicious ? (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-sm font-medium">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                <span>Format Suspicious</span>
              </div>
            ) : format_valid ? (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-sm font-medium">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                <span>Valid Format</span>
              </div>
            ) : (
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm font-medium">
                <XCircle className="w-4 h-4 text-rose-400" />
                <span>Invalid Format</span>
              </div>
            )}

            {result?.id && (
              <a
                href={`/api/reports/certificate/${result.id}`}
                download={`verification_certificate_${result.id}.pdf`}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-md shadow-blue-500/20 transition cursor-pointer"
                title="Download Official Verification Certificate (PDF)"
              >
                <FileDown className="w-4 h-4" />
                <span>PDF Cert</span>
              </a>
            )}
          </div>
        </div>

        {/* Confidence Progress Bar */}
        <div className="mt-4">
          <div className="flex justify-between text-xs text-slate-400 mb-1 font-mono">
            <span>Model Confidence</span>
            <span>{confidencePercent}%</span>
          </div>
          <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
            <div
              className={`h-full transition-all duration-500 ${
                confidencePercent > 80
                  ? 'bg-blue-500'
                  : confidencePercent > 50
                  ? 'bg-amber-500'
                  : 'bg-rose-500'
              }`}
              style={{ width: `${confidencePercent}%` }}
            ></div>
          </div>
        </div>

        {/* Validation Reason Banner */}
        <div
          className={`mt-4 p-3.5 rounded-xl border flex items-start gap-2.5 text-xs leading-relaxed ${
            isSuspicious
              ? 'bg-amber-500/5 border-amber-500/20 text-amber-200'
              : format_valid
              ? 'bg-emerald-500/5 border-emerald-500/20 text-emerald-200'
              : 'bg-rose-500/5 border-rose-500/20 text-rose-200'
          }`}
        >
          <Info className="w-4 h-4 shrink-0 mt-0.5 opacity-80" />
          <div>
            <span className="font-semibold block mb-0.5">Validation Diagnostics:</span>
            {validation_reason || 'No detailed diagnostic reason provided.'}
          </div>
        </div>

        {/* Extracted Demographic Fields Table */}
        <div className="mt-5">
          <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-2.5">
            Extracted Fields
          </h4>
          <div className="space-y-2">
            {/* ID Number */}
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="flex items-center gap-2.5">
                <CreditCard className="w-4 h-4 text-blue-400" />
                <div>
                  <div className="text-[11px] text-slate-400">Document ID Number</div>
                  <div className="text-sm font-mono font-medium text-slate-200">
                    {extracted_fields?.id_number || (
                      <span className="text-slate-500 italic">Not detected</span>
                    )}
                  </div>
                </div>
              </div>
              {extracted_fields?.id_number && (
                <button
                  onClick={() => copyToClipboard(extracted_fields.id_number, 'id')}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                  title="Copy ID"
                >
                  {copiedField === 'id' ? (
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                  ) : (
                    <Copy className="w-3.5 h-3.5" />
                  )}
                </button>
              )}
            </div>

            {/* Name */}
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="flex items-center gap-2.5">
                <User className="w-4 h-4 text-emerald-400" />
                <div>
                  <div className="text-[11px] text-slate-400">Cardholder Name</div>
                  <div className="text-sm font-medium text-slate-200">
                    {extracted_fields?.name || (
                      <span className="text-slate-500 italic">Not detected</span>
                    )}
                  </div>
                </div>
              </div>
              {extracted_fields?.name && (
                <button
                  onClick={() => copyToClipboard(extracted_fields.name, 'name')}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                  title="Copy Name"
                >
                  {copiedField === 'name' ? (
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                  ) : (
                    <Copy className="w-3.5 h-3.5" />
                  )}
                </button>
              )}
            </div>

            {/* Date of Birth */}
            <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/60 border border-slate-800">
              <div className="flex items-center gap-2.5">
                <Calendar className="w-4 h-4 text-purple-400" />
                <div>
                  <div className="text-[11px] text-slate-400">Date of Birth (DOB)</div>
                  <div className="text-sm font-mono font-medium text-slate-200">
                    {extracted_fields?.dob || (
                      <span className="text-slate-500 italic">Not detected</span>
                    )}
                  </div>
                </div>
              </div>
              {extracted_fields?.dob && (
                <button
                  onClick={() => copyToClipboard(extracted_fields.dob, 'dob')}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                  title="Copy DOB"
                >
                  {copiedField === 'dob' ? (
                    <Check className="w-3.5 h-3.5 text-emerald-400" />
                  ) : (
                    <Copy className="w-3.5 h-3.5" />
                  )}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Footer / Timestamp */}
      <div className="mt-5 pt-3 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-500">
        <div className="flex items-center gap-1.5">
          <Clock className="w-3.5 h-3.5" />
          <span>Processed: {formattedDate}</span>
        </div>
        <span className="font-mono text-[10px] bg-slate-800/60 px-2 py-0.5 rounded text-slate-400">
          Supervised RF Model v1.0
        </span>
      </div>
    </div>
  );
}
