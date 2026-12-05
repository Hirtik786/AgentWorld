import React from 'react';
import { useAppStore } from '../../store/appStore';
import { StopCircle, ArrowRight } from 'lucide-react';

export const LiveRunScreen: React.FC = () => {
  const stopRun = useAppStore((s) => s.stopRun);
  const setScreen = useAppStore((s) => s.setScreen);

  return (
    <div className="max-w-5xl mx-auto px-4 py-12 text-center space-y-4">
      <h2 className="text-2xl font-bold text-slate-900">Live Simulation Run</h2>
      <p className="text-slate-600">Actions and events are processing in real-time.</p>
      <div className="pt-4 flex justify-center gap-3">
        <button
          onClick={stopRun}
          className="flex items-center gap-2 px-5 py-2.5 bg-red-600 hover:bg-red-700 text-white rounded-xl font-semibold shadow-xs transition"
        >
          <StopCircle size={18} />
          <span>Stop Simulation</span>
        </button>
        <button
          onClick={() => setScreen('results')}
          className="flex items-center gap-1.5 px-5 py-2.5 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 rounded-xl font-semibold"
        >
          <span>View Damage Report</span>
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
};
