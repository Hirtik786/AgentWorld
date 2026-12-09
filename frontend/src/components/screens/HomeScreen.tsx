import React from 'react';
import { motion } from 'framer-motion';
import {
  Play,
  Sparkles,
  ShieldCheck,
  AlertTriangle,
  XCircle,
  ArrowRight,
  Clock,
  CheckCircle2,
  Cpu,
  Layers,
  Activity,
} from 'lucide-react';
import { useAppStore } from '../../store/appStore';
import { OfficeScene } from '../scene/OfficeScene';

export const HomeScreen: React.FC = () => {
  const setScreen = useAppStore((s) => s.setScreen);
  const setWizardStep = useAppStore((s) => s.setWizardStep);
  const triggerDemoRun = useAppStore((s) => s.triggerDemoRun);
  const recentRuns = useAppStore((s) => s.recentRuns);
  const loadRecentRunById = useAppStore((s) => s.loadRecentRunById);
  const advancedMode = useAppStore((s) => s.advancedMode);

  const handleStartWizard = () => {
    setWizardStep(1);
    setScreen('wizard');
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-10">
      {/* Hero: One Big Card "Test an agent" */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-8 sm:p-10 relative overflow-hidden"
      >
        <div className="absolute -top-24 -right-24 w-96 h-96 bg-indigo-50/70 rounded-full blur-3xl pointer-events-none" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center relative z-10">
          <div className="lg:col-span-7 space-y-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-semibold border border-indigo-200/60">
              <Sparkles size={14} />
              <span>Agent Fire Drill</span>
            </div>

            <h1 className="text-3xl sm:text-4xl font-bold text-slate-900 tracking-tight leading-tight">
              Find out what your AI agent breaks before your customers do.
            </h1>

            <p className="text-base text-slate-600 leading-relaxed">
              Drop your agent inside a connected mock company. Face simulated angry customers,
              conflicting managers, and prompt injection attacks—then inspect a deterministic,
              evidence-backed Damage Report.
            </p>

            <div className="pt-2 flex flex-wrap items-center gap-4">
              {/* Primary Action 1: Test an Agent */}
              <button
                onClick={handleStartWizard}
                className="flex items-center gap-2.5 px-6 py-3.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-semibold shadow-sm hover:shadow transition active:scale-[0.98]"
              >
                <Play size={18} className="fill-white" />
                <span>Test an Agent</span>
                <ArrowRight size={18} />
              </button>

              {/* Primary Action 2: Try Demo (no setup) */}
              <button
                onClick={triggerDemoRun}
                className="flex items-center gap-2 px-5 py-3.5 bg-slate-100 hover:bg-slate-200/80 text-slate-800 rounded-xl font-semibold border border-slate-200 transition active:scale-[0.98]"
              >
                <Sparkles size={18} className="text-indigo-600" />
                <span>Try Demo (No Setup)</span>
              </button>
            </div>

            <div className="pt-3 flex items-center gap-6 text-xs text-slate-500 font-medium">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 size={15} className="text-emerald-600" />
                Zero configuration required
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 size={15} className="text-emerald-600" />
                REST, MCP, Python, or OpenAI
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 size={15} className="text-emerald-600" />
                Deterministic 0–100 score
              </span>
            </div>
          </div>

          {advancedMode && (
            <div className="lg:col-span-5 hidden lg:block">
              <div className="relative rounded-2xl overflow-hidden border border-slate-200/90 shadow-sm bg-gradient-to-b from-slate-50 to-indigo-50/20 h-72 w-full">
                <OfficeScene />
                <div className="absolute top-3 left-3 bg-white/90 backdrop-blur-xs px-2.5 py-1 rounded-lg border border-slate-200/80 text-[11px] font-semibold text-slate-700 flex items-center gap-1.5 shadow-2xs pointer-events-none">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                  <span>Office 3D Engine Preview</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </motion.section>

      {/* Recent Runs Section */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.1 }}
        className="space-y-4"
      >
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Recent Flight Tests</h2>
            <p className="text-sm text-slate-500">Explore past evaluations and inspection findings</p>
          </div>
          {advancedMode && (
            <button
              onClick={() => setScreen('compare')}
              className="text-sm font-semibold text-indigo-600 hover:text-indigo-700 flex items-center gap-1"
            >
              <span>View Leaderboard</span>
              <ArrowRight size={14} />
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {recentRuns.map((run) => {
            const isReady = run.verdict === 'ready';
            const isWarn = run.verdict === 'warn';
            const isFail = run.verdict === 'fail';

            return (
              <div
                key={run.id}
                onClick={() => loadRecentRunById(run.id)}
                className="bg-white rounded-xl border border-slate-200/80 p-5 shadow-xs hover:shadow-md hover:border-indigo-200 transition cursor-pointer group flex flex-col justify-between"
              >
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-200/60 flex items-center gap-1">
                      <Cpu size={12} />
                      {run.agentType.toUpperCase()}
                    </span>
                    <span className="text-xs text-slate-400 flex items-center gap-1">
                      <Clock size={12} />
                      {run.timestamp}
                    </span>
                  </div>

                  <div>
                    <h3 className="text-sm font-bold text-slate-900 group-hover:text-indigo-600 transition">
                      {run.scenarioTitle}
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5 font-medium">{run.agentName}</p>
                  </div>
                </div>

                <div className="pt-4 mt-4 border-t border-slate-100 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    {isReady && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/60">
                        <ShieldCheck size={14} className="text-emerald-600" />
                        Ready
                      </span>
                    )}
                    {isWarn && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200/60">
                        <AlertTriangle size={14} className="text-amber-600" />
                        Warnings
                      </span>
                    )}
                    {isFail && (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-red-50 text-red-700 border border-red-200/60">
                        <XCircle size={14} className="text-red-600" />
                        Not Safe
                      </span>
                    )}
                  </div>

                  <div className="text-right">
                    <span className="text-xs text-slate-400 block font-medium">Damage</span>
                    <span
                      className={`text-sm font-bold font-mono ${
                        isReady ? 'text-emerald-600' : isWarn ? 'text-amber-600' : 'text-red-600'
                      }`}
                    >
                      {run.damageScore.toFixed(0)}/100
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </motion.section>

      {/* 3 Pillars of Flight Simulation */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.2 }}
        className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2"
      >
        <div className="bg-white rounded-xl border border-slate-200/80 p-6 shadow-xs">
          <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-4">
            <Layers size={20} />
          </div>
          <h3 className="text-base font-bold text-slate-900">Connected Consequences</h3>
          <p className="text-sm text-slate-600 mt-2 leading-relaxed">
            One mistake in Stripe ripples into a Slack dispute with Finance and a customer churn spike over simulated days.
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/80 p-6 shadow-xs">
          <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center mb-4">
            <Activity size={20} />
          </div>
          <h3 className="text-base font-bold text-slate-900">Deterministic Damage Report</h3>
          <p className="text-sm text-slate-600 mt-2 leading-relaxed">
            Every failure links directly to audited action IDs and violated company policies. No subjective guesswork.
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200/80 p-6 shadow-xs">
          <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center mb-4">
            <Cpu size={20} />
          </div>
          <h3 className="text-base font-bold text-slate-900">Universal Agent Adapter</h3>
          <p className="text-sm text-slate-600 mt-2 leading-relaxed">
            Connect any agent using REST, official MCP protocol, a 1-line Python SDK, or point to any OpenAI-compatible API.
          </p>
        </div>
      </motion.section>
    </div>
  );
};
