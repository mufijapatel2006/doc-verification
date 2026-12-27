import React, { useState, useRef, useEffect } from 'react';
import { Upload, Image as ImageIcon, FileCheck, AlertCircle, RefreshCw, Sparkles, FileText } from 'lucide-react';

export default function UploadZone({ onVerificationComplete, isLoading, setIsLoading, onError }) {
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [samples, setSamples] = useState([]);
  const fileInputRef = useRef(null);

  // Fetch available synthetic sample presets for 1-click testing
  useEffect(() => {
    fetch('/api/samples')
      .then((res) => res.json())
      .then((data) => {
        if (Array.isArray(data)) setSamples(data);
      })
      .catch((err) => console.debug('Failed to load sample shortcuts:', err));
  }, []);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleChange = (e) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      processFile(e.target.files[0]);
    }
  };

  const processFile = (file) => {
    // Validate file size: 10MB
    if (file.size > 10 * 1024 * 1024) {
      onError('File size exceeds 10 MB limit.');
      return;
    }

    const validExtensions = ['.jpg', '.jpeg', '.png', '.webp', '.pdf'];
    const hasValidExt = validExtensions.some((ext) => file.name.toLowerCase().endsWith(ext));
    if (!hasValidExt) {
      onError(`Unsupported file type. Please upload JPG, PNG, WEBP, or PDF.`);
      return;
    }

    setSelectedFile(file);
    if (file.type.startsWith('image/')) {
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
    } else {
      setPreviewUrl(null);
    }

    uploadFile(file);
  };

  const uploadFile = async (file) => {
    setIsLoading(true);
    onError(null);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Upload failed with status ${response.status}`);
      }

      onVerificationComplete(data);
    } catch (err) {
      onError(err.message || 'An error occurred while analyzing the document.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSampleClick = async (sample) => {
    setIsLoading(true);
    onError(null);
    try {
      const imgRes = await fetch(sample.path);
      if (!imgRes.ok) throw new Error('Failed to load sample image');
      const blob = await imgRes.blob();
      const file = new File([blob], sample.filename, { type: 'image/png' });
      setSelectedFile(file);
      setPreviewUrl(sample.path);
      await uploadFile(file);
    } catch (err) {
      onError(`Could not test sample: ${err.message}`);
      setIsLoading(false);
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
    onError(null);
  };

  return (
    <div className="bg-slate-900/90 border border-slate-800/80 rounded-2xl p-6 shadow-xl backdrop-blur">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-2">
          <FileCheck className="w-5 h-5 text-blue-400" />
          <h2 className="text-lg font-semibold text-white">Upload Document</h2>
        </div>
        {selectedFile && (
          <button
            onClick={handleReset}
            className="text-xs text-slate-400 hover:text-white flex items-center gap-1 transition px-2 py-1 rounded hover:bg-slate-800"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Reset
          </button>
        )}
      </div>

      {/* Drag and Drop Zone */}
      <div
        className={`relative border-2 border-dashed rounded-xl p-8 transition-all flex flex-col items-center justify-center text-center cursor-pointer min-h-[220px] ${
          dragActive
            ? 'border-blue-500 bg-blue-500/10 scale-[1.01]'
            : 'border-slate-700 hover:border-slate-600 bg-slate-950/40'
        } ${isLoading ? 'opacity-60 pointer-events-none' : ''}`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,.pdf"
          className="hidden"
          onChange={handleChange}
        />

        {previewUrl ? (
          <div className="flex flex-col items-center space-y-3">
            <div className="relative group max-h-48 overflow-hidden rounded-lg border border-slate-700 bg-slate-900 shadow-md">
              <img
                src={previewUrl}
                alt="Document Preview"
                className="max-h-40 object-contain mx-auto"
              />
            </div>
            <p className="text-xs font-mono text-slate-400 truncate max-w-xs">
              {selectedFile?.name}
            </p>
          </div>
        ) : selectedFile ? (
          <div className="flex flex-col items-center space-y-2">
            <FileText className="w-12 h-12 text-blue-400" />
            <p className="text-sm font-medium text-slate-200">{selectedFile.name}</p>
            <p className="text-xs text-slate-400">{(selectedFile.size / 1024).toFixed(1)} KB</p>
          </div>
        ) : (
          <div className="flex flex-col items-center space-y-3">
            <div className="w-14 h-14 rounded-full bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400 shadow-inner">
              <Upload className="w-7 h-7" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-200">
                <span className="text-blue-400 font-semibold underline underline-offset-4">Click to upload</span> or drag and drop
              </p>
              <p className="text-xs text-slate-400 mt-1">
                Aadhaar, PAN, Passport, or Driving License (PNG, JPG, WEBP, PDF up to 10MB)
              </p>
            </div>
          </div>
        )}

        {isLoading && (
          <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm rounded-xl flex flex-col items-center justify-center gap-3">
            <div className="w-9 h-9 border-3 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
            <p className="text-sm font-medium text-blue-400 animate-pulse">
              Running OCR & ML classification...
            </p>
          </div>
        )}
      </div>

      {/* 1-Click Test Samples */}
      {samples.length > 0 && (
        <div className="mt-5 pt-4 border-t border-slate-800/80">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mb-2 font-medium">
            <Sparkles className="w-3.5 h-3.5 text-amber-400" />
            <span>1-Click Test Samples (Synthetic Dataset):</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {samples.map((sample) => (
              <button
                key={sample.class}
                type="button"
                disabled={isLoading}
                onClick={() => handleSampleClick(sample)}
                className="text-xs py-2 px-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 hover:text-white border border-slate-700/80 hover:border-blue-500/50 transition flex items-center justify-center gap-1.5 shadow-sm truncate disabled:opacity-50"
              >
                <span className="w-2 h-2 rounded-full bg-blue-400"></span>
                <span className="truncate">{sample.title.replace(' Sample', '')}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
