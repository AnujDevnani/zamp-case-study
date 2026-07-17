import { useState } from 'react';
import LiveRunView from './components/LiveRunView';
import Dashboard from './components/Dashboard';
import { Activity, LayoutDashboard } from 'lucide-react';

function App() {
  const [activeTab, setActiveTab] = useState('live');

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-indigo-500/30 overflow-hidden relative">
      {/* Background Glow Effects */}
      <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/40 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] rounded-full bg-purple-900/40 blur-[120px] pointer-events-none" />

      <header className="glass sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
          <div className="flex items-center gap-3 cursor-default">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/30">
              <span className="font-bold text-white text-xl">Z</span>
            </div>
            <h1 className="text-2xl font-extrabold tracking-tight text-white">
              Zamp<span className="text-indigo-400 text-xl font-light ml-1">AI</span>
            </h1>
          </div>
          
          <nav className="flex space-x-2 bg-slate-900/50 p-1.5 rounded-xl border border-white/5">
            <button 
              onClick={() => setActiveTab('live')}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-lg font-medium transition-all duration-300 ${activeTab === 'live' ? 'bg-indigo-500/20 text-indigo-300 shadow-[inset_0_1px_1px_rgba(255,255,255,0.1)]' : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'}`}
            >
              <Activity className="w-4 h-4" />
              Live Pipeline
            </button>
            <button 
              onClick={() => setActiveTab('dashboard')}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-lg font-medium transition-all duration-300 ${activeTab === 'dashboard' ? 'bg-indigo-500/20 text-indigo-300 shadow-[inset_0_1px_1px_rgba(255,255,255,0.1)]' : 'text-slate-400 hover:text-slate-200 hover:bg-white/5'}`}
            >
              <LayoutDashboard className="w-4 h-4" />
              History
            </button>
          </nav>
        </div>
      </header>
      
      <main className="max-w-7xl mx-auto p-6 py-12 relative z-10">
        <div className="animate-slide-up">
          {activeTab === 'live' ? <LiveRunView /> : <Dashboard />}
        </div>
      </main>
    </div>
  );
}

export default App;
