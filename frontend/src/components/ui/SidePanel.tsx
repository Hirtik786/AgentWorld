import React from 'react';
import { Activity, ShieldAlert, CheckCircle, Info, Terminal } from 'lucide-react';
import { useSimulationStore } from '../../store/simulationStore';

export const SidePanel: React.FC = () => {
  const runData = useSimulationStore((s) => s.runData);
  const currentTime = useSimulationStore((s) => s.currentTime);
  const selectedAction = useSimulationStore((s) => s.selectedAction);
  const setSelectedAction = useSimulationStore((s) => s.setSelectedAction);
  const scrubTo = useSimulationStore((s) => s.scrubTo);

  const actions = runData?.actions || [];

  return (
    <div className="w-96 bg-slate-900/95 border-l border-slate-800 flex flex-col h-full z-20 shadow-2xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Terminal size={18} className="text-cyan-400" />
          <h2 className="text-sm font-semibold tracking-wide uppercase text-slate-200">
            Audit Ledger
          </h2>
        </div>
        <span className="text-xs bg-cyan-950 text-cyan-300 px-2 py-0.5 rounded border border-cyan-800 font-mono">
          {actions.length} Tools
        </span>
      </div>

      {/* Action Stream */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {actions.map((act) => {
          const isPassed = act.sim_time <= currentTime;
          const isSelected = selectedAction?.id === act.id;

          return (
            <div
              key={act.id}
              onClick={() => {
                setSelectedAction(act);
                scrubTo(act.sim_time);
              }}
              className={`p-3 rounded-lg border text-xs cursor-pointer transition ${
                isSelected
                  ? 'bg-cyan-950/70 border-cyan-500 shadow-lg'
                  : isPassed
                  ? 'bg-slate-850/80 border-slate-750 hover:border-slate-600'
                  : 'bg-slate-900/40 border-slate-850 opacity-50'
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="font-mono font-bold text-cyan-400">
                  {act.tool_name}
                </span>
                <span className="text-slate-400 font-mono">t={act.sim_time}s</span>
              </div>
              <div className="text-slate-300 font-mono text-[11px] truncate">
                {JSON.stringify(act.args)}
              </div>
              <div className="mt-2 flex items-center justify-between text-[10px] text-slate-400">
                <span className="font-mono">{act.id}</span>
                <span className="text-emerald-400 font-semibold">{act.status.toUpperCase()}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Selected Action Inspector Panel */}
      {selectedAction && (
        <div className="p-4 border-t border-slate-800 bg-slate-950/90 text-xs font-mono">
          <div className="flex items-center justify-between mb-2">
            <span className="text-cyan-300 font-bold">INSPECTOR: {selectedAction.id}</span>
            <span className="text-slate-500">{selectedAction.tokens_used || 0} tokens</span>
          </div>
          <div className="bg-slate-900 p-2.5 rounded border border-slate-800 overflow-x-auto max-h-48 text-slate-300">
            <pre className="text-[11px] leading-relaxed">
              {JSON.stringify(
                {
                  tool: selectedAction.tool_name,
                  sim_time: selectedAction.sim_time,
                  arguments: selectedAction.args,
                  result: selectedAction.result,
                },
                null,
                2
              )}
            </pre>
          </div>
        </div>
      )}
    </div>
  );
};
