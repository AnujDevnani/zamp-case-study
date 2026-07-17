import { useState, useEffect } from 'react';
import { RefreshCw, Database } from 'lucide-react';

export default function Dashboard() {
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchRuns = () => {
    setLoading(true);
    fetch('http://127.0.0.1:8000/runs')
      .then(res => res.json())
      .then(data => {
        setRuns(data);
        setLoading(false);
      })
      .catch(e => {
        console.error(e);
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchRuns();
  }, []);

  return (
    <div className="max-w-6xl mx-auto animate-slide-up">
      <div className="glass-card overflow-hidden">
        <div className="p-6 border-b border-white/10 bg-white/5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-indigo-500/20 rounded-lg border border-indigo-500/30">
              <Database className="w-5 h-5 text-indigo-400" />
            </div>
            <h2 className="text-xl font-bold text-slate-100">Execution History</h2>
          </div>
          <button
            onClick={fetchRuns}
            className="flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg border border-white/10 transition-colors text-sm font-medium"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        {loading && runs.length === 0 ? (
          <div className="p-16 text-center">
            <div className="w-12 h-12 rounded-full border-4 border-slate-700 border-t-indigo-500 animate-spin mx-auto mb-4"></div>
            <p className="text-slate-400 font-medium">Loading history...</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-black/20 text-slate-400 font-semibold text-xs tracking-wider uppercase">
                <tr>
                  <th className="py-4 px-6 border-b border-white/10">Timestamp</th>
                  <th className="py-4 px-6 border-b border-white/10">Input File</th>
                  <th className="py-4 px-6 border-b border-white/10">Vendor</th>
                  <th className="py-4 px-6 border-b border-white/10">Amount</th>
                  <th className="py-4 px-6 border-b border-white/10">Decision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {runs.map((run) => (
                  <tr key={run.run_id} className="hover:bg-white/5 transition-colors group">
                    <td className="py-4 px-6 text-slate-400 font-mono text-xs">
                      {new Date(run.timestamp).toLocaleString()}
                    </td>
                    <td className="py-4 px-6 font-medium text-slate-200 group-hover:text-indigo-300 transition-colors">
                      {run.file_name}
                    </td>
                    <td className="py-4 px-6 text-slate-300">{run.vendor_name}</td>
                    <td className="py-4 px-6 text-slate-300 font-mono">${run.total_amount}</td>
                    <td className="py-4 px-6">
                      <span className={`inline-flex items-center px-2.5 py-1 rounded-md text-xs font-bold border ${run.decision === 'APPROVE' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                          run.decision === 'REJECT' ? 'bg-rose-500/10 text-rose-400 border-rose-500/20' :
                            'bg-amber-500/10 text-amber-400 border-amber-500/20'
                        }`}>
                        {run.decision}
                      </span>
                    </td>
                  </tr>
                ))}
                {runs.length === 0 && !loading && (
                  <tr>
                    <td colSpan="5" className="py-16 text-center">
                      <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-slate-800 mb-4 border border-slate-700">
                        <Database className="w-6 h-6 text-slate-500" />
                      </div>
                      <p className="text-slate-400 font-medium">No execution history found.</p>
                      <p className="text-slate-500 text-sm mt-1">Run the pipeline first to see results here.</p>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
