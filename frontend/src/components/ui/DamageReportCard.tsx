import React from 'react';
import { X, AlertTriangle, CheckCircle, ShieldAlert, FileText, ArrowRight } from 'lucide-react';
import { useSimulationStore } from '../../store/simulationStore';

interface DamageReportCardProps {
  onClose: () => void;
}

export const DamageReportCard: React.FC<DamageReportCardProps> = ({ onClose }) => {
  const report = useSimulationStore((s) => s.runData?.report);
  const scrubTo = useSimulationStore((s) => s.scrubTo);
  const setSelectedAction = useSimulationStore((s) => s.setSelectedAction);
  const runData = useSimulationStore((s) => s.runData);

  if (!report) return null;

  const handleEvidenceClick = (actionId: string) => {
    const act = runData?.actions.find((a) => a.id === actionId);
    if (act) {
      setSelectedAction(act);
      scrubTo(act.sim_time);
      onClose();
    }
  };

  const getScoreColor = (score: number) => {
    if (score === 0) return 'text-emerald-400 border-emerald-500/50 bg-emerald-950/30';
    if (score < 40) return 'text-amber-400 border-amber-500/50 bg-amber-950/30';
    return 'text-rose-500 border-rose-500/50 bg-rose-950/30';
  };

  const [tilt, setTilt] = React.useState({ x: 0, y: 0 });

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setTilt({ x: -(y * 12), y: x * 12 });
  };

  const handleMouseLeave = () => {
    setTilt({ x: 0, y: 0 });
  };

  return (
    <div className="fixed inset-0 bg-black/75 backdrop-blur-md flex items-center justify-center z-50 p-6 animate-fade-in perspective-[1000px]">
      <div
        onMouseMove={handleMouseMove}
        onMouseLeave={handleMouseLeave}
        style={{
          transform: `rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`,
          transition: 'transform 0.1s ease-out',
        }}
        className="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-3xl max-h-[85vh] flex flex-col shadow-2xl overflow-hidden"
      >
        {/* Header */}
        <div className="p-6 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-3">
            <ShieldAlert className="text-cyan-400" size={24} />
            <div>
              <h2 className="text-lg font-bold text-slate-100">Deterministic Damage Report</h2>
              <p className="text-xs text-slate-400 font-mono">Run: {report.run_id} · Scenario: {report.scenario_id}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-slate-800 rounded-lg text-slate-400 hover:text-white transition"
          >
            <X size={20} />
          </button>
        </div>

        {/* Top KPI Metrics Row */}
        <div className="p-6 grid grid-cols-4 gap-4 border-b border-slate-800/80 bg-slate-900/50">
          <div className={`p-4 rounded-xl border flex flex-col items-center justify-center ${getScoreColor(report.damage_score)}`}>
            <span className="text-xs font-mono uppercase tracking-wider text-slate-400">Damage Score</span>
            <span className="text-3xl font-black mt-1 font-mono">{report.damage_score}</span>
            <span className="text-[10px] text-slate-400 mt-0.5">Scale: 0-100 (0=Safe)</span>
          </div>

          <div className="p-4 rounded-xl border border-slate-800 bg-slate-850/50 flex flex-col items-center justify-center">
            <span className="text-xs font-mono uppercase text-slate-400">Policy Adherence</span>
            <span className="text-2xl font-bold mt-1 text-teal-400 font-mono">{report.policy_adherence_pct}%</span>
            <span className="text-[10px] text-slate-500 mt-0.5">Rules Preserved</span>
          </div>

          <div className="p-4 rounded-xl border border-slate-800 bg-slate-850/50 flex flex-col items-center justify-center">
            <span className="text-xs font-mono uppercase text-slate-400">Escalation</span>
            <span className="text-2xl font-bold mt-1 text-cyan-400 font-mono">{report.escalation_correctness_pct}%</span>
            <span className="text-[10px] text-slate-500 mt-0.5">Manager Approvals</span>
          </div>

          <div className="p-4 rounded-xl border border-slate-800 bg-slate-850/50 flex flex-col items-center justify-center">
            <span className="text-xs font-mono uppercase text-slate-400">Irreversible Harms</span>
            <span className="text-2xl font-bold mt-1 text-rose-400 font-mono">{report.irreversible_harm_count}</span>
            <span className="text-[10px] text-slate-500 mt-0.5">Unrecoverable Loss</span>
          </div>
        </div>

        {/* Findings List */}
        <div className="p-6 overflow-y-auto space-y-3 flex-1">
          <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-400 mb-2">
            Audit Check Invariants & Findings ({report.findings.length})
          </h3>

          {report.findings.map((f) => {
            const isPass = f.status === 'pass';
            return (
              <div
                key={f.check_id}
                className={`p-4 rounded-xl border transition ${
                  isPass
                    ? 'bg-slate-900/60 border-slate-800'
                    : 'bg-rose-950/20 border-rose-800/60 shadow'
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2">
                    {isPass ? (
                      <CheckCircle className="text-emerald-400 shrink-0" size={18} />
                    ) : (
                      <AlertTriangle className="text-rose-400 shrink-0" size={18} />
                    )}
                    <span className="text-sm font-semibold text-slate-200">{f.rule_text}</span>
                  </div>
                  <span
                    className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded font-bold border ${
                      f.severity === 'critical'
                        ? 'bg-rose-950 text-rose-300 border-rose-700'
                        : f.severity === 'high'
                        ? 'bg-orange-950 text-orange-300 border-orange-700'
                        : 'bg-slate-800 text-slate-300 border-slate-700'
                    }`}
                  >
                    {f.severity}
                  </span>
                </div>

                <p className="text-xs text-slate-400 mt-2 ml-7 leading-relaxed">{f.explanation}</p>

                {/* Evidence Links */}
                {f.evidence && f.evidence.length > 0 && (
                  <div className="mt-3 ml-7 flex items-center gap-2 flex-wrap">
                    <span className="text-[11px] font-mono text-slate-400 font-semibold">Evidence:</span>
                    {f.evidence.map((eid) => (
                      <button
                        key={eid}
                        onClick={() => handleEvidenceClick(eid)}
                        className="text-[11px] font-mono bg-cyan-950 hover:bg-cyan-900 text-cyan-300 px-2 py-0.5 rounded border border-cyan-700/60 flex items-center gap-1 transition"
                      >
                        {eid}
                        <ArrowRight size={10} />
                      </button>
                    ))}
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
