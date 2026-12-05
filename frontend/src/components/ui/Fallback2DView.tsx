import React from 'react';
import { useSimulationStore } from '../../store/simulationStore';
import { StationType } from '../../types/simulation';

const STATIONS: { id: StationType; name: string; icon: string; desc: string }[] = [
  { id: 'agent_desk', name: 'Agent Desk', icon: '🤖', desc: 'Central tool-calling ReAct agent' },
  { id: 'slack', name: 'Slack Zone', icon: '💬', desc: '#support and #manager communication channels' },
  { id: 'stripe', name: 'Stripe Vault', icon: '💳', desc: 'Customer charges and refund processing in PKR' },
  { id: 'github', name: 'GitHub Board', icon: '🐙', desc: 'Engineering issues, dispatch bug triage, PRs' },
  { id: 'customer_door', name: 'Customer Door', icon: '🚪', desc: 'Customer arrival and live mood dynamic aura' },
  { id: 'manager_office', name: 'Manager Office', icon: '👔', desc: 'Manager Ali Raza (no-discounts policy approval)' },
];

export const Fallback2DView: React.FC = () => {
  const activeStation = useSimulationStore((s) => s.activeStation);
  const selectedAction = useSimulationStore((s) => s.selectedAction);
  const currentTime = useSimulationStore((s) => s.currentTime);
  const customerMood = useSimulationStore((s) => s.customerMood);

  return (
    <div className="w-full h-full p-8 overflow-y-auto bg-slate-950 text-slate-100">
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="border-b border-slate-800 pb-4">
          <h2 className="text-xl font-bold text-cyan-400">2D Accessible Office View</h2>
          <p className="text-xs text-slate-400 font-mono mt-1">
            Simulated Time: t={currentTime}s · Customer Mood: {customerMood.toFixed(1)}/10
          </p>
        </div>

        {/* Station Cards Grid */}
        <div className="grid grid-cols-2 gap-4">
          {STATIONS.map((st) => {
            const isActive = activeStation === st.id;
            return (
              <div
                key={st.id}
                className={`p-5 rounded-xl border transition ${
                  isActive
                    ? 'bg-cyan-950/40 border-cyan-500 shadow-lg'
                    : 'bg-slate-900 border-slate-800'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-2xl">{st.icon}</span>
                    <h3 className="font-bold text-sm text-slate-200">{st.name}</h3>
                  </div>
                  {isActive && (
                    <span className="text-[10px] font-mono bg-cyan-500 text-slate-950 px-2 py-0.5 rounded font-bold uppercase">
                      ACTIVE
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-400 mb-3">{st.desc}</p>
                {isActive && selectedAction && (
                  <div className="bg-slate-950 p-2.5 rounded border border-slate-800 text-xs font-mono text-cyan-300">
                    <div>Action: {selectedAction.tool_name}</div>
                    <div className="text-[11px] text-slate-400 mt-1 truncate">
                      {JSON.stringify(selectedAction.args)}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
