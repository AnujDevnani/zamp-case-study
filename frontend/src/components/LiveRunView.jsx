import { useState, useEffect } from 'react';
import { Upload, Loader2, CheckCircle, XCircle, AlertTriangle, ChevronRight, FileText } from 'lucide-react';

export default function LiveRunView() {
  const [file, setFile] = useState(null);
  const [runId, setRunId] = useState(null);
  const [stages, setStages] = useState([
    { id: 'ingest', name: 'Document Ingestion', status: 'pending', snippet: '' },
    { id: 'extract', name: 'AI Extraction', status: 'pending', snippet: '' },
    { id: 'match', name: 'Database Match', status: 'pending', snippet: '' },
    { id: 'validate', name: 'Rules Validation', status: 'pending', snippet: '' },
    { id: 'decide', name: 'Final Decision', status: 'pending', snippet: '' }
  ]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [finalResult, setFinalResult] = useState(null);
  const [error, setError] = useState(null);

  const handleUpload = async () => {
    if (!file) return;
    setIsProcessing(true);
    setFinalResult(null);
    setError(null);
    setStages(stages.map(s => ({ ...s, status: 'pending', snippet: '' })));

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('http://127.0.0.1:8000/runs', {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) throw new Error("Upload failed. Check backend connection.");
      const data = await res.json();
      setRunId(data.run_id);

      const evtSource = new EventSource(`http://127.0.0.1:8000/runs/${data.run_id}/stream`);

      evtSource.onmessage = (event) => {
        const parsed = JSON.parse(event.data);
        if (parsed.node === 'DONE' || parsed.node === 'ERROR') {
          evtSource.close();
          setIsProcessing(false);
          if (parsed.node === 'ERROR') setError(parsed.snippet);

          fetch(`http://127.0.0.1:8000/runs/${data.run_id}`)
            .then(r => r.json())
            .then(resData => setFinalResult(resData))
            .catch(e => console.error("Failed to fetch final results", e));
        } else {
          setStages(prev => prev.map(s =>
            s.id === parsed.node
              ? { ...s, status: 'completed', snippet: parsed.snippet }
              : (s.status === 'pending' && prev.findIndex(x => x.id === s.id) === prev.findIndex(x => x.id === parsed.node) + 1)
                ? { ...s, status: 'processing' }
                : s
          ));
        }
      };

      evtSource.onerror = () => {
        evtSource.close();
        setIsProcessing(false);
        setError("Connection to stream lost.");
      };

    } catch (e) {
      console.error(e);
      setError(e.message);
      setIsProcessing(false);
    }
  };

  const getStatusIcon = (status) => {
    if (status === 'completed') return <CheckCircle className="text-emerald-400 w-6 h-6 animate-pulse-glow rounded-full" />;
    if (status === 'processing' || (status === 'pending' && isProcessing)) return <Loader2 className="text-indigo-400 w-6 h-6 animate-spin" />;
    return <div className="w-6 h-6 rounded-full border-2 border-slate-700 bg-slate-800/50" />;
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">

      {/* Upload Section */}
      <div className="glass-card p-8 animate-slide-up">
        <div className="flex flex-col md:flex-row items-center gap-8">
          <div className="flex-1 w-full">
            <h2 className="text-xl font-semibold mb-2 text-slate-100">Upload Invoice</h2>
            <p className="text-slate-400 text-sm mb-6">Drop a PDF or image to start the automated pipeline.</p>
            <label className={`flex flex-col items-center justify-center border-2 border-dashed rounded-xl px-6 py-12 transition-all cursor-pointer ${file ? 'border-indigo-500 bg-indigo-500/10' : 'border-slate-700 hover:border-indigo-400 hover:bg-white/5'}`}>
              <input type="file" className="hidden" onChange={e => setFile(e.target.files[0])} />
              <Upload className={`w-10 h-10 mb-4 transition-colors ${file ? 'text-indigo-400' : 'text-slate-500'}`} />
              <span className="text-base font-medium text-slate-300 text-center">
                {file ? <span className="text-indigo-300 flex items-center gap-2"><FileText className="w-4 h-4" /> {file.name}</span> : "Click or drag file to upload"}
              </span>
            </label>
          </div>

          <div className="w-full md:w-auto flex justify-center">
            <button
              onClick={handleUpload}
              disabled={!file || isProcessing}
              className="relative overflow-hidden group px-8 py-4 bg-indigo-600 text-white font-semibold rounded-xl hover:bg-indigo-500 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-[0_0_20px_rgba(79,70,229,0.3)] hover:shadow-[0_0_30px_rgba(79,70,229,0.5)]"
            >
              <div className="absolute inset-0 bg-white/20 translate-y-full group-hover:translate-y-0 transition-transform duration-300 ease-out" />
              <span className="relative flex items-center gap-2">
                {isProcessing ? (
                  <><Loader2 className="w-5 h-5 animate-spin" /> Processing Pipeline...</>
                ) : (
                  <>Execute Pipeline <ChevronRight className="w-5 h-5" /></>
                )}
              </span>
            </button>
          </div>
        </div>
        {error && <div className="mt-4 p-4 bg-red-900/30 border border-red-500/50 rounded-lg text-red-300 text-sm flex items-center gap-2"><AlertTriangle className="w-4 h-4" /> {error}</div>}
      </div>

      {/* Pipeline Stages */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        {stages.map((stage, idx) => (
          <div key={stage.id} className={`p-5 rounded-2xl border backdrop-blur-md transition-all duration-500 animate-slide-up delay-${(idx + 1) * 100} ${stage.status === 'completed' ? 'border-indigo-500/50 bg-indigo-900/20 shadow-[0_0_15px_rgba(79,70,229,0.15)]' :
              stage.status === 'processing' ? 'border-indigo-400 bg-white/10 shadow-[0_0_20px_rgba(99,102,241,0.2)]' :
                'border-white/10 bg-white/5'
            }`}>
            <div className="flex items-center justify-between mb-4">
              <span className="font-bold text-slate-500 text-xs tracking-wider uppercase">Stage 0{idx + 1}</span>
              {getStatusIcon(stage.status)}
            </div>
            <h3 className={`font-semibold mb-3 ${stage.status === 'completed' ? 'text-indigo-200' : 'text-slate-300'}`}>{stage.name}</h3>

            <div className={`h-16 text-sm flex items-center ${stage.snippet ? 'opacity-100' : 'opacity-0'} transition-opacity duration-300`}>
              {stage.snippet && (
                <p className="text-slate-400 bg-black/30 p-2.5 rounded-lg border border-white/5 w-full line-clamp-2" title={stage.snippet}>
                  {stage.snippet}
                </p>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Final Result Card */}
      {finalResult && (
        <div className={`p-8 rounded-2xl border backdrop-blur-xl animate-slide-up shadow-2xl relative overflow-hidden ${finalResult.decision === 'APPROVE' ? 'bg-emerald-900/20 border-emerald-500/50' :
            finalResult.decision === 'REJECT' ? 'bg-rose-900/20 border-rose-500/50' :
              'bg-amber-900/20 border-amber-500/50'
          }`}>
          {/* Decorative glow */}
          <div className={`absolute -right-20 -top-20 w-64 h-64 rounded-full blur-3xl opacity-20 ${finalResult.decision === 'APPROVE' ? 'bg-emerald-500' :
              finalResult.decision === 'REJECT' ? 'bg-rose-500' : 'bg-amber-500'
            }`} />

          <div className="relative z-10 flex flex-col md:flex-row gap-8">
            <div className="flex-1">
              <h2 className={`text-3xl font-extrabold mb-2 flex items-center gap-3 ${finalResult.decision === 'APPROVE' ? 'text-emerald-400' :
                  finalResult.decision === 'REJECT' ? 'text-rose-400' : 'text-amber-400'
                }`}>
                {finalResult.decision === 'APPROVE' && <CheckCircle className="w-8 h-8" />}
                {finalResult.decision === 'REJECT' && <XCircle className="w-8 h-8" />}
                {finalResult.decision === 'FLAG_FOR_REVIEW' && <AlertTriangle className="w-8 h-8" />}
                {finalResult.decision}
              </h2>
              <p className="text-slate-400 mb-6 font-medium">Pipeline execution finished successfully.</p>

              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-black/20 p-4 rounded-xl border border-white/5">
                    <span className="text-xs text-slate-500 uppercase tracking-wider block mb-1">Extracted Vendor</span>
                    <span className="font-semibold text-slate-200">{finalResult.vendor}</span>
                  </div>
                  <div className="bg-black/20 p-4 rounded-xl border border-white/5">
                    <span className="text-xs text-slate-500 uppercase tracking-wider block mb-1">Invoice Total</span>
                    <span className="font-semibold text-slate-200">${finalResult.amount}</span>
                  </div>
                </div>
                <div className="bg-black/20 p-4 rounded-xl border border-white/5">
                  <span className="text-xs text-slate-500 uppercase tracking-wider block mb-1">Matched PO Reference</span>
                  <span className="font-semibold text-indigo-300">{finalResult.matched_po || 'No Match Found'}</span>
                </div>
              </div>
            </div>

            <div className="flex-1 bg-black/30 p-6 rounded-xl border border-white/5 flex flex-col">
              <span className="text-xs text-slate-500 uppercase tracking-wider block mb-3 font-semibold">Decision Reasoning Trace</span>
              <p className="text-slate-300 leading-relaxed font-mono text-sm flex-1">
                {finalResult.reasoning.split(' | ').map((line, i) => (
                  <span key={i} className="block mb-2 before:content-['>'] before:mr-2 before:text-indigo-500">{line}</span>
                ))}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
