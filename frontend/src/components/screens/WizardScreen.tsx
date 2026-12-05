import React from 'react';
import { useAppStore } from '../../store/appStore';
import { Play } from 'lucide-react';

export const WizardScreen: React.FC = () => {
  const setScreen = useAppStore((s) => s.setScreen);
  const startRun = useAppStore((s) => s.startRun);

  return (
    <div className="max-w-4xl mx-auto px-4 py-12 text-center space-y-4">
      <h2 className="text-2xl font-bold text-slate-900">Agent Test Wizard</h2>
      <p className="text-slate-600">Configure your agent, choose a scenario, and start the flight simulation.</p>
      <div className="pt-4 flex justify-center gap-3">
        <button
          onClick={startRun}
          className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-semibold shadow-xs transition"
        >
          <Play size={18} />
          <span>Launch Run</span>
        </button>
        <button
          onClick={() => setScreen('home')}
          className="px-5 py-3 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl font-semibold"
        >
          Cancel
        </button>
      </div>
    </div>
  );
};
