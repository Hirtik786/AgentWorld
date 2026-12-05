import React, { useState, useEffect } from 'react';
import { useAppStore } from '../../store/appStore';
import { Sparkles, ArrowRight, ArrowLeft, X, CheckCircle2, HelpCircle } from 'lucide-react';

interface TourStep {
  title: string;
  description: string;
  actionHint: string;
  targetScreen?: 'home' | 'wizard' | 'live' | 'results' | 'compare';
}

const TOUR_STEPS: TourStep[] = [
  {
    title: 'Welcome to AgentWorld',
    description:
      'A flight simulator for AI agents. Test how your agents handle angry customers, conflicting coworker demands, and corporate policy rules before deploying to production.',
    actionHint: 'Click "Try demo" or "Test an agent" to start immediately.',
    targetScreen: 'home',
  },
  {
    title: 'Universal Agent Connection',
    description:
      'Plug in any agent in seconds. Choose between a REST endpoint, Python function, standard MCP server, or raw OpenAI-compatible LLM.',
    actionHint: 'Instant green/red connection checks detect errors with actionable fix hints.',
    targetScreen: 'wizard',
  },
  {
    title: 'Plain-English Simulation Timeline',
    description:
      'Watch your agent take actions across simulated business days. See ripple effects across Slack, Stripe, and GitHub in real time, or toggle the 3D Office View.',
    actionHint: 'The simulated clock runs deterministically so every consequence is reproducible.',
    targetScreen: 'live',
  },
  {
    title: 'Evidence-Backed Damage Report',
    description:
      'Receive a deterministic 0-100 score and a clear verdict. Every finding cites exact action IDs and includes concrete code fixes.',
    actionHint: 'Share report links, export print-ready PDFs, or rank agents on the Leaderboard.',
    targetScreen: 'results',
  },
];

export const GuidedTour: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const currentScreen = useAppStore((s) => s.currentScreen);
  const setScreen = useAppStore((s) => s.setScreen);

  useEffect(() => {
    const hasSeenTour = localStorage.getItem('agentworld_tour_seen');
    if (!hasSeenTour) {
      // Auto-open for first-time visitors after a brief delay
      const timer = setTimeout(() => {
        setIsOpen(true);
      }, 1000);
      return () => clearTimeout(timer);
    }
  }, []);

  const handleDismiss = () => {
    localStorage.setItem('agentworld_tour_seen', 'true');
    setIsOpen(false);
  };

  const handleNext = () => {
    if (currentStep < TOUR_STEPS.length - 1) {
      const nextStep = currentStep + 1;
      setCurrentStep(nextStep);
      const target = TOUR_STEPS[nextStep].targetScreen;
      if (target && target !== currentScreen) {
        setScreen(target);
      }
    } else {
      handleDismiss();
    }
  };

  const handlePrev = () => {
    if (currentStep > 0) {
      const prevStep = currentStep - 1;
      setCurrentStep(prevStep);
      const target = TOUR_STEPS[prevStep].targetScreen;
      if (target && target !== currentScreen) {
        setScreen(target);
      }
    }
  };

  const handleRestart = () => {
    setCurrentStep(0);
    setIsOpen(true);
    setScreen('home');
  };

  if (!isOpen) {
    return (
      <button
        onClick={handleRestart}
        aria-label="Restart Quick Tour"
        title="Quick Tour"
        className="fixed bottom-5 right-5 z-40 p-2.5 bg-white hover:bg-slate-50 text-slate-600 hover:text-indigo-600 rounded-full shadow-md border border-slate-200 transition flex items-center gap-1.5 text-xs font-semibold focus-visible:ring-2 focus-visible:ring-indigo-500"
      >
        <HelpCircle size={18} className="text-indigo-600" />
        <span className="hidden sm:inline">Tour</span>
      </button>
    );
  }

  const step = TOUR_STEPS[currentStep];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="AgentWorld Guided Tour"
      className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-4 bg-slate-900/30 backdrop-blur-xs animate-fade-in"
    >
      <div className="bg-white border border-slate-200 rounded-2xl shadow-xl max-w-lg w-full p-6 space-y-5 text-slate-900 focus-visible:outline-hidden">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600">
              <Sparkles size={16} />
            </div>
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">
              Quick Tour ({currentStep + 1} of {TOUR_STEPS.length})
            </span>
          </div>

          <button
            onClick={handleDismiss}
            aria-label="Close tour"
            className="p-1 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition focus-visible:ring-2 focus-visible:ring-indigo-500"
          >
            <X size={18} />
          </button>
        </div>

        {/* Progress Dots */}
        <div className="flex items-center gap-1.5" role="progressbar" aria-valuenow={currentStep + 1} aria-valuemin={1} aria-valuemax={TOUR_STEPS.length}>
          {TOUR_STEPS.map((_, i) => (
            <div
              key={i}
              className={`h-1.5 rounded-full transition-all duration-300 ${
                i === currentStep
                  ? 'w-8 bg-indigo-600'
                  : i < currentStep
                  ? 'w-3 bg-indigo-300'
                  : 'w-3 bg-slate-200'
              }`}
            />
          ))}
        </div>

        {/* Content */}
        <div className="space-y-2">
          <h3 className="text-lg font-bold text-slate-900 tracking-tight">{step.title}</h3>
          <p className="text-sm text-slate-600 leading-relaxed">{step.description}</p>
          <div className="mt-3 p-3 bg-slate-50 border border-slate-100 rounded-xl text-xs text-slate-500 flex items-start gap-2">
            <CheckCircle2 size={15} className="text-emerald-600 mt-0.5 shrink-0" />
            <span>{step.actionHint}</span>
          </div>
        </div>

        {/* Footer controls */}
        <div className="flex items-center justify-between pt-2 border-t border-slate-100">
          <button
            onClick={handleDismiss}
            className="text-xs font-semibold text-slate-400 hover:text-slate-600 transition"
          >
            Skip tour
          </button>

          <div className="flex items-center gap-2">
            {currentStep > 0 && (
              <button
                onClick={handlePrev}
                className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-semibold transition flex items-center gap-1"
              >
                <ArrowLeft size={14} />
                Back
              </button>
            )}
            <button
              onClick={handleNext}
              className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-xs transition flex items-center gap-1.5"
            >
              {currentStep === TOUR_STEPS.length - 1 ? 'Get Started' : 'Next'}
              <ArrowRight size={14} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
