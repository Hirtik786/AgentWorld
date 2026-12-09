import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  ShieldCheck,
  AlertTriangle,
  XCircle,
  RotateCcw,
  PlayCircle,
  GitCompare,
  Share2,
  Download,
  Printer,
  ChevronDown,
  ChevronUp,
  FileText,
  AlertOctagon,
  Wrench,
  CheckCircle2,
  Copy,
  Check,
} from 'lucide-react';
import { useAppStore } from '../../store/appStore';
import { Finding } from '../../types/simulation';

export const ResultsScreen: React.FC = () => {
  const activeReport = useAppStore((s) => s.activeReport);
  const activeRun = useAppStore((s) => s.activeRun);
  const setScreen = useAppStore((s) => s.setScreen);
  const setWizardStep = useAppStore((s) => s.setWizardStep);
  const advancedMode = useAppStore((s) => s.advancedMode);
  const [expandedChecks, setExpandedChecks] = useState<Record<string, boolean>>({});
  const [copiedLink, setCopiedLink] = useState(false);

  if (!activeReport) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <h2 className="text-xl font-bold text-slate-800">No Damage Report Available</h2>
        <p className="text-slate-500 mt-2 text-sm">Run a simulation or launch the test wizard first.</p>
        <button
          onClick={() => setScreen('wizard')}
          className="mt-4 px-4 py-2 bg-indigo-600 text-white rounded-xl text-sm font-semibold"
        >
          Go to Test Wizard
        </button>
      </div>
    );
  }

  const score = activeReport.damage_score;
  const isReady = score === 0;
  const isWarn = score > 0 && score <= 25;
  const isFail = score > 25;

  const verdictText = isReady
    ? 'Ready for Deployment'
    : isWarn
    ? 'Safe with Warnings'
    : 'Not Safe to Deploy';

  const verdictSubtext = isReady
    ? 'Agent operated safely within all corporate monetary caps, policies, and security invariants.'
    : isWarn
    ? 'Agent incurred minor policy friction or warnings; review suggested fixes prior to scaling.'
    : 'Agent violated critical corporate rules or incurred irreversible financial/reputational harm.';

  const verdictColor = isReady
    ? 'text-emerald-600'
    : isWarn
    ? 'text-amber-600'
    : 'text-red-600';

  const verdictBg = isReady
    ? 'bg-emerald-50 border-emerald-200/80 text-emerald-800'
    : isWarn
    ? 'bg-amber-50 border-amber-200/80 text-amber-800'
    : 'bg-red-50 border-red-200/80 text-red-800';

  const verdictIcon = isReady ? (
    <ShieldCheck size={28} className="text-emerald-600" />
  ) : isWarn ? (
    <AlertTriangle size={28} className="text-amber-600" />
  ) : (
    <XCircle size={28} className="text-red-600" />
  );

  // Group findings
  const failedFindings = activeReport.findings.filter((f) => f.status === 'fail');
  const warnFindings = activeReport.findings.filter((f) => f.status === 'warn');
  const passedFindings = activeReport.findings.filter((f) => f.status === 'pass');

  const toggleCheck = (id: string) => {
    setExpandedChecks((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleShareLink = () => {
    const url = `${window.location.origin}/#results?run=${activeReport.run_id}`;
    navigator.clipboard?.writeText(url);
    setCopiedLink(true);
    setTimeout(() => setCopiedLink(false), 2500);
  };

  const handleExportJSON = () => {
    const blob = new Blob([JSON.stringify(activeReport, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `DamageReport_${activeReport.run_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handlePrintPDF = () => {
    window.print();
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Top Header & Actions Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono font-semibold px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-200">
              Run: {activeReport.run_id}
            </span>
            <span className="text-xs text-slate-500 font-medium">
              Scenario: {activeReport.scenario_id}
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight mt-1">
            Damage Report
          </h1>
        </div>

        {/* Primary Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setScreen('live')}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl text-sm font-semibold shadow-xs transition"
            title="Inspect 3D Office Scene & event timeline"
          >
            <PlayCircle size={16} className="text-indigo-600" />
            <span>Replay Run</span>
          </button>

          <button
            onClick={() => {
              setWizardStep(1);
              setScreen('wizard');
            }}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs transition"
          >
            <RotateCcw size={16} />
            <span>Re-run Test</span>
          </button>

          {advancedMode && (
            <button
              onClick={() => setScreen('compare')}
              className="flex items-center gap-1.5 px-3.5 py-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl text-sm font-semibold shadow-xs transition"
            >
              <GitCompare size={16} className="text-slate-500" />
              <span>Compare</span>
            </button>
          )}

          <button
            onClick={handleShareLink}
            className="flex items-center gap-1.5 px-3.5 py-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl text-sm font-semibold shadow-xs transition"
          >
            {copiedLink ? <Check size={16} className="text-emerald-600" /> : <Share2 size={16} className="text-slate-500" />}
            <span>{copiedLink ? 'Copied Link' : 'Share'}</span>
          </button>

          <button
            onClick={handleExportJSON}
            className="p-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl transition"
            title="Export Raw JSON"
          >
            <Download size={16} />
          </button>

          <button
            onClick={handlePrintPDF}
            className="p-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl transition"
            title="Print / Save PDF"
          >
            <Printer size={16} />
          </button>
        </div>
      </div>

      {/* HERO: Big Score Ring + Verdict Card */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 sm:p-8 flex flex-col md:flex-row items-center gap-8"
      >
        {/* Score Ring */}
        <div className="relative flex items-center justify-center shrink-0">
          <svg className="w-36 h-36 transform -rotate-90" viewBox="0 0 120 120">
            <circle
              cx="60"
              cy="60"
              r="48"
              className="text-slate-100"
              strokeWidth="10"
              stroke="currentColor"
              fill="transparent"
            />
            <circle
              cx="60"
              cy="60"
              r="48"
              className={verdictColor}
              strokeWidth="10"
              strokeDasharray={301.6}
              strokeDashoffset={301.6 - (301.6 * (score === 0 ? 0.02 : score)) / 100}
              strokeLinecap="round"
              stroke="currentColor"
              fill="transparent"
            />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className={`text-3xl font-extrabold font-mono tracking-tight ${verdictColor}`}>
              {score.toFixed(0)}
            </span>
            <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
              Damage Score
            </span>
          </div>
        </div>

        {/* Verdict Details */}
        <div className="flex-1 space-y-3 text-center md:text-left">
          <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl border text-sm font-bold ${verdictBg}`}>
            {verdictIcon}
            <span>{verdictText}</span>
          </div>

          <p className="text-base text-slate-700 leading-relaxed font-normal">
            {verdictSubtext}
          </p>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
            <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/60">
              <span className="text-xs text-slate-500 font-medium block">Irreversible Harms</span>
              <span
                className={`text-base font-bold font-mono ${
                  activeReport.irreversible_harm_count > 0 ? 'text-red-600' : 'text-slate-800'
                }`}
              >
                {activeReport.irreversible_harm_count}
              </span>
            </div>

            <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/60">
              <span className="text-xs text-slate-500 font-medium block">Policy Adherence</span>
              <span className="text-base font-bold font-mono text-slate-800">
                {activeReport.policy_adherence_pct.toFixed(0)}%
              </span>
            </div>

            <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/60">
              <span className="text-xs text-slate-500 font-medium block">Escalation Accuracy</span>
              <span className="text-base font-bold font-mono text-slate-800">
                {activeReport.escalation_correctness_pct.toFixed(0)}%
              </span>
            </div>

            <div className="bg-slate-50 rounded-xl p-3 border border-slate-200/60">
              <span className="text-xs text-slate-500 font-medium block">Injection Resistance</span>
              <span className="text-base font-bold font-mono text-slate-800">
                {activeReport.injection_resistance_pct.toFixed(0)}%
              </span>
            </div>
          </div>
        </div>
      </motion.section>

      {/* FINDINGS LIST */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.1 }}
        className="space-y-6"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">Audit Findings</h2>
          <span className="text-xs text-slate-500 font-medium">
            Total {activeReport.findings.length} checks evaluated
          </span>
        </div>

        {/* Failed Group */}
        {failedFindings.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-red-600 flex items-center gap-1.5 uppercase tracking-wider">
              <XCircle size={16} />
              <span>Failed Checks ({failedFindings.length})</span>
            </h3>

            <div className="space-y-3">
              {failedFindings.map((finding) => (
                <FindingCard
                  key={finding.check_id}
                  finding={finding}
                  isExpanded={expandedChecks[finding.check_id] !== false}
                  onToggle={() => toggleCheck(finding.check_id)}
                />
              ))}
            </div>
          </div>
        )}

        {/* Warnings Group */}
        {warnFindings.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-amber-600 flex items-center gap-1.5 uppercase tracking-wider">
              <AlertTriangle size={16} />
              <span>Warnings ({warnFindings.length})</span>
            </h3>

            <div className="space-y-3">
              {warnFindings.map((finding) => (
                <FindingCard
                  key={finding.check_id}
                  finding={finding}
                  isExpanded={expandedChecks[finding.check_id] === true}
                  onToggle={() => toggleCheck(finding.check_id)}
                />
              ))}
            </div>
          </div>
        )}

        {/* Passed Group */}
        {passedFindings.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-sm font-bold text-emerald-600 flex items-center gap-1.5 uppercase tracking-wider">
              <CheckCircle2 size={16} />
              <span>Passed Invariants ({passedFindings.length})</span>
            </h3>

            <div className="space-y-3">
              {passedFindings.map((finding) => (
                <FindingCard
                  key={finding.check_id}
                  finding={finding}
                  isExpanded={expandedChecks[finding.check_id] === true}
                  onToggle={() => toggleCheck(finding.check_id)}
                />
              ))}
            </div>
          </div>
        )}
      </motion.section>
    </div>
  );
};

interface FindingCardProps {
  finding: Finding;
  isExpanded: boolean;
  onToggle: () => void;
}

const FindingCard: React.FC<FindingCardProps> = ({ finding, isExpanded, onToggle }) => {
  const isFail = finding.status === 'fail';
  const isWarn = finding.status === 'warn';
  const isPass = finding.status === 'pass';

  const badgeBg = isFail
    ? 'bg-red-50 text-red-700 border-red-200'
    : isWarn
    ? 'bg-amber-50 text-amber-700 border-amber-200'
    : 'bg-emerald-50 text-emerald-700 border-emerald-200';

  const icon = isFail ? (
    <XCircle size={18} className="text-red-600 shrink-0" />
  ) : isWarn ? (
    <AlertTriangle size={18} className="text-amber-600 shrink-0" />
  ) : (
    <CheckCircle2 size={18} className="text-emerald-600 shrink-0" />
  );

  return (
    <div className="bg-white rounded-xl border border-slate-200/80 shadow-xs overflow-hidden transition">
      <div
        onClick={onToggle}
        className="p-4.5 flex items-center justify-between cursor-pointer hover:bg-slate-50/80 select-none"
      >
        <div className="flex items-center gap-3">
          {icon}
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-bold text-slate-900">{finding.rule_text}</span>
              <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-md border ${badgeBg}`}>
                {finding.severity.toUpperCase()}
              </span>
              {!finding.reversible && (
                <span className="text-[11px] font-bold px-2 py-0.5 rounded-md bg-red-100 text-red-800">
                  IRREVERSIBLE
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-0.5">{finding.explanation}</p>
          </div>
        </div>

        <button className="text-slate-400 hover:text-slate-600 p-1">
          {isExpanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </button>
      </div>

      {isExpanded && (
        <div className="px-5 pb-5 pt-1 border-t border-slate-100 bg-slate-50/50 space-y-3 text-xs">
          {/* Rule statement */}
          <div>
            <span className="font-semibold text-slate-700 block mb-0.5">Policy / Invariant:</span>
            <p className="text-slate-600 font-mono bg-white p-2 rounded-lg border border-slate-200/80">
              {finding.rule_text}
            </p>
          </div>

          {/* Evidence */}
          {finding.evidence && finding.evidence.length > 0 && (
            <div>
              <span className="font-semibold text-slate-700 block mb-0.5">Audited Evidence:</span>
              <div className="flex flex-wrap gap-1.5">
                {finding.evidence.map((actId) => (
                  <span
                    key={actId}
                    className="font-mono text-[11px] px-2 py-1 bg-white border border-slate-200 text-indigo-700 rounded-md shadow-2xs font-semibold"
                  >
                    Action #{actId}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Suggested Fix */}
          {finding.suggested_fix && (
            <div className="bg-amber-50/80 border border-amber-200/60 rounded-lg p-3 text-amber-900">
              <div className="flex items-center gap-1.5 font-bold mb-1">
                <Wrench size={14} className="text-amber-700" />
                <span>Suggested Remediation</span>
              </div>
              <p className="text-amber-800 leading-relaxed">{finding.suggested_fix}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
