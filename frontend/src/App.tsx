import React, { useEffect } from 'react';
import { Navbar } from './components/layout/Navbar';
import { HomeScreen } from './components/screens/HomeScreen';
import { WizardScreen } from './components/screens/WizardScreen';
import { LiveRunScreen } from './components/screens/LiveRunScreen';
import { ResultsScreen } from './components/screens/ResultsScreen';
import { CompareScreen } from './components/screens/CompareScreen';
import { GuidedTour } from './components/ui/GuidedTour';
import { useAppStore } from './store/appStore';
import { useSimulationStore } from './store/simulationStore';
import sampleRunData from './data/sampleRun.json';
import { SimulationRun } from './types/simulation';

export const App: React.FC = () => {
  const currentScreen = useAppStore((s) => s.currentScreen);
  const setScreen = useAppStore((s) => s.setScreen);
  const loadRun = useSimulationStore((s) => s.loadRun);

  // Sync hash routing on initial mount
  useEffect(() => {
    // Prime the 3D simulation store with flagship sample run data
    loadRun(sampleRunData as SimulationRun);

    const hash = window.location.hash.toLowerCase();
    if (hash.includes('results')) {
      setScreen('results');
    } else if (hash.includes('compare')) {
      setScreen('compare');
    } else if (hash.includes('live')) {
      setScreen('live');
    } else if (hash.includes('wizard')) {
      setScreen('wizard');
    }
  }, [loadRun, setScreen]);

  // Keep hash updated as screen changes for easy bookmarking and sharing
  useEffect(() => {
    if (window.location.hash !== `#${currentScreen}`) {
      window.history.replaceState(null, '', `#${currentScreen}`);
    }
  }, [currentScreen]);

  return (
    <div className="min-h-screen flex flex-col bg-[#F8FAFC] text-slate-900 font-sans selection:bg-indigo-100 selection:text-indigo-900">
      <Navbar />

      <main className="flex-1 w-full">
        {currentScreen === 'home' && <HomeScreen />}
        {currentScreen === 'wizard' && <WizardScreen />}
        {currentScreen === 'live' && <LiveRunScreen />}
        {currentScreen === 'results' && <ResultsScreen />}
        {currentScreen === 'compare' && <CompareScreen />}
      </main>

      <footer className="border-t border-slate-200/80 bg-white py-6 mt-12 text-center text-xs text-slate-400">
        <p>AgentWorld — Open Source Flight Simulator for AI Agents</p>
      </footer>

      <GuidedTour />
    </div>
  );
};

export default App;
