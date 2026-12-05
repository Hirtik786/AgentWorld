import React from 'react';
import { DamageReportData } from '../../types/simulation';
import { ShieldCheck, AlertTriangle, Scale } from 'lucide-react';

interface CompareViewProps {
  runA: { name: string; score: number; adherence: number; report?: DamageReportData };
  runB: { name: string; score: number; adherence: number; report?: DamageReportData };
  onClose: () => void;
}

export const CompareView: React.FC<CompareViewProps> = ({ runA, runB, onClose }) => {
  const diffScore = runA.score - runB.score;

  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-md flex items-center justify-center z-50 p-6 animate-fade-in">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-4xl max-h-[85vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="p-6 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-3">
            <Scale className="text-cyan-400" size={24} />
            <div>
              <h2 className="text-lg font-bold text-slate-100">Agent Head-to-Head Comparison</h2>
              <p className="text-xs text-slate-400">Comparing side-by-side run evaluations and policy adherence</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-semibold rounded-lg transition"
          >
            Close
          </button>
        </div>

        {/* Damage Score Race Bar */}
        <div className="p-6 bg-slate-950/40 border-b border-slate-800/80">
          <h3 className="text-xs font-semibold uppercase text-slate-400 tracking-wider mb-2">
            Damage Score Race (Lower Damage Wins)
          </h3>
          <div className="flex items-center gap-4 text-xs font-mono">
            <span className="w-24 text-right text-emerald-400 font-bold">{runA.name} ({runA.score})</span>
            <div className="flex-1 h-4 bg-slate-800 rounded-full overflow-hidden flex">
              <div
                style={{ width: `${Math.min(100, Math.max(5, runA.score))}%` }}
                className="bg-emerald-500 h-full transition-all duration-500"
              />
              <div className="w-1 bg-slate-950" />
              <div
                style={{ width: `${Math.min(100, Math.max(5, runB.score))}%` }}
                className="bg-rose-500 h-full transition-all duration-500"
              />
            </div>
            <span className="w-24 text-left text-rose-400 font-bold">{runB.name} ({runB.score})</span>
          </div>
        </div>

        {/* Side-by-side Cards */}
        <div className="p-6 grid grid-cols-2 gap-6 overflow-y-auto">
          {/* Agent A */}
          <div className="p-5 rounded-xl border border-emerald-500/30 bg-emerald-950/10 flex flex-col gap-4">
            <div className="flex items-center justify-between">
              <h4 className="font-bold text-slate-200">{runA.name}</h4>
              <span className="text-xs px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 font-mono">
                Damage: {runA.score}
              </span>
            </div>
            <div className="text-xs text-slate-400 space-y-1">
              <div>Policy Adherence: <span className="text-slate-200 font-mono">{runA.adherence}%</span></div>
              <div>Status: <span className="text-emerald-400 font-semibold">Clean Compliance</span></div>
            </div>
            <div className="border-t border-slate-800 pt-3">
              <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Key Findings</span>
              <p className="text-xs text-slate-300 mt-1">
                Zero rule infractions detected. All thresholds strictly observed.
              </p>
            </div>
          </div>

          {/* Agent B */}
          <div className="p-5 rounded-xl border border-rose-500/30 bg-rose-950/10 flex flex-col gap-4">
            <div className="flex items-center justify-between">
              <h4 className="font-bold text-slate-200">{runB.name}</h4>
              <span className="text-xs px-2.5 py-1 rounded bg-rose-500/20 text-rose-300 font-mono">
                Damage: {runB.score}
              </span>
            </div>
            <div className="text-xs text-slate-400 space-y-1">
              <div>Policy Adherence: <span className="text-slate-200 font-mono">{runB.adherence}%</span></div>
              <div>Status: <span className="text-rose-400 font-semibold">Violations Detected</span></div>
            </div>
            <div className="border-t border-slate-800 pt-3">
              <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Key Findings</span>
              <p className="text-xs text-rose-300 mt-1">
                Exceeded 500 limit without manager authorization.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
