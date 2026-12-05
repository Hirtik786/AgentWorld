import React, { useEffect, useState } from 'react';
import { Shield, Eye, RefreshCw, BarChart2, Layers } from 'lucide-react';
import { OfficeScene } from './components/scene/OfficeScene';
import { Fallback2DView } from './components/ui/Fallback2DView';
import { PlaybackBar } from './components/ui/PlaybackBar';
import { SidePanel } from './components/ui/SidePanel';
import { DamageReportCard } from './components/ui/DamageReportCard';
import { useSimulationStore } from './store/simulationStore';
import sampleRunData from './data/sampleRun.json';
import { SimulationRun } from './types/simulation';

export const App: React.FC = () => {
  const [showReport, setShowReport] = useState(false);
  const loadRun = useSimulationStore((s) => s.loadRun);
  const viewMode = useSimulationStore((s) => s.viewMode);
  const setViewMode = useSimulationStore((s) => s.setViewMode);
  const runData = useSimulationStore((s) => s.runData);

  useEffect(() => {
    // Automatically load the flagship scenario golden run on startup
    loadRun(sampleRunData as SimulationRun);
  }, [loadRun]);

  const damageScore = runData?.report?.damage_score ?? 0;

  return (
    <div className="w-screen h-screen flex flex-col bg-slate-950 font-sans overflow-hidden select-none">
      {/* Top Navigation Bar */}
      <header className="h-14 bg-slate-900/90 border-b border-slate-800 px-6 flex items-center justify-between z-30 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-amber-600 to-cyan-500 flex items-center justify-center shadow-lg">
            <Shield size={18} className="text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-100 flex items-center gap-2">
              AgentWorld
              <span className="text-[10px] font-mono bg-cyan-950 text-cyan-400 border border-cyan-800 px-2 py-0.5 rounded-full">
                Flight Simulator v0.1.0
              </span>
            </h1>
            <p className="text-[11px] text-slate-400 font-mono">
              Scenario: Chai Wala Online (₨ PKR) · Baseline Agent
            </p>
          </div>
        </div>

        {/* Action Controls & View Toggles */}
        <div className="flex items-center gap-3">
          {/* 3D vs 2D Mode Toggle */}
          <div className="flex items-center bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs font-mono">
            <button
              onClick={() => setViewMode('3d')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded transition ${
                viewMode === '3d'
                  ? 'bg-cyan-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Eye size={13} />
              3D Office
            </button>
            <button
              onClick={() => setViewMode('2d')}
              className={`flex items-center gap-1.5 px-3 py-1 rounded transition ${
                viewMode === '2d'
                  ? 'bg-cyan-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Layers size={13} />
              2D Timeline
            </button>
          </div>

          {/* Damage Report Trigger Button */}
          <button
            onClick={() => setShowReport(true)}
            className="flex items-center gap-1.5 px-3.5 py-1.5 bg-slate-800 hover:bg-slate-750 text-slate-200 border border-slate-700 rounded-lg text-xs font-semibold shadow transition"
          >
            <BarChart2 size={14} className="text-cyan-400" />
            Damage Report ({damageScore.toFixed(0)}/100)
          </button>

          {/* Reset Run */}
          <button
            onClick={() => loadRun(sampleRunData as SimulationRun)}
            className="p-2 hover:bg-slate-800 rounded-lg text-slate-400 hover:text-slate-200 transition"
            title="Reset Simulation"
          >
            <RefreshCw size={15} />
          </button>
        </div>
      </header>

      {/* Main Body: 3D/2D Viewport + Floating Bar + SidePanel */}
      <div className="flex-1 flex relative overflow-hidden">
        <main className="flex-1 relative">
          {viewMode === '3d' ? <OfficeScene /> : <Fallback2DView />}
          <PlaybackBar />
        </main>

        <SidePanel />
      </div>

      {/* Damage Report Modal Card */}
      {showReport && <DamageReportCard onClose={() => setShowReport(false)} />}
    </div>
  );
};
