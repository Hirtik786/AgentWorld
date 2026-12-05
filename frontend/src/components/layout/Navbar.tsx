import React from 'react';
import { Shield, PlayCircle, BarChart3, GitCompare, Home, Sparkles } from 'lucide-react';
import { useAppStore } from '../../store/appStore';
import { ScreenType } from '../../types/app';

export const Navbar: React.FC = () => {
  const currentScreen = useAppStore((s) => s.currentScreen);
  const setScreen = useAppStore((s) => s.setScreen);
  const isLiveRunning = useAppStore((s) => s.isLiveRunning);
  const triggerDemoRun = useAppStore((s) => s.triggerDemoRun);

  const navItems: { id: ScreenType; label: string; icon: React.ReactNode; badge?: string }[] = [
    { id: 'home', label: 'Home', icon: <Home size={18} /> },
    { id: 'wizard', label: 'Test Agent', icon: <PlayCircle size={18} /> },
    {
      id: 'live',
      label: 'Live Run',
      icon: (
        <span className="relative flex h-2 w-2 mr-1">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-600"></span>
        </span>
      ),
      badge: isLiveRunning ? 'Running' : undefined,
    },
    { id: 'results', label: 'Damage Report', icon: <BarChart3 size={18} /> },
    { id: 'compare', label: 'Leaderboard', icon: <GitCompare size={18} /> },
  ];

  return (
    <>
      <header className="sticky top-0 z-40 w-full bg-white/95 backdrop-blur border-b border-slate-200/80 shadow-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          {/* Brand Logo */}
          <div
            onClick={() => setScreen('home')}
            className="flex items-center gap-3 cursor-pointer group focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-indigo-500 rounded-xl"
            role="button"
            tabIndex={0}
            aria-label="AgentWorld Home"
            onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && setScreen('home')}
          >
            <div className="w-10 h-10 rounded-xl bg-indigo-600 flex items-center justify-center text-white shadow-md shadow-indigo-600/20 group-hover:bg-indigo-700 transition">
              <Shield size={22} className="stroke-[2.2]" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold text-slate-900 tracking-tight">AgentWorld</span>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200/60 hidden sm:inline">
                  Flight Simulator
                </span>
              </div>
              <p className="text-xs text-slate-500 font-medium hidden sm:block">Test AI agents in under 2 minutes</p>
            </div>
          </div>

          {/* Desktop Navigation Links */}
          <nav className="hidden md:flex items-center gap-1 bg-slate-100/80 p-1.5 rounded-xl border border-slate-200/60" aria-label="Main Navigation">
            {navItems.map((item) => {
              const isActive = currentScreen === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setScreen(item.id)}
                  aria-current={isActive ? 'page' : undefined}
                  className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-sm font-medium transition-all focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:outline-hidden ${
                    isActive
                      ? 'bg-white text-indigo-600 shadow-xs font-semibold'
                      : 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/50'
                  }`}
                >
                  {item.icon}
                  <span>{item.label}</span>
                  {item.badge && (
                    <span className="text-[10px] font-bold px-1.5 py-0.5 rounded-md bg-indigo-100 text-indigo-700">
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Quick Demo CTA */}
          <div className="flex items-center gap-3">
            <button
              onClick={triggerDemoRun}
              aria-label="Try built-in demo agent"
              className="flex items-center gap-2 px-4 py-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200/80 rounded-xl text-sm font-semibold transition active:scale-95 focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:outline-hidden"
              title="Run baseline agent on flagship Chai Wala scenario with zero setup"
            >
              <Sparkles size={16} className="text-indigo-600" />
              <span>Try Demo</span>
            </button>
          </div>
        </div>
      </header>

      {/* Mobile Bottom Navigation Bar */}
      <nav
        aria-label="Mobile Navigation"
        className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/95 backdrop-blur border-t border-slate-200 flex items-center justify-around py-2 px-1 shadow-lg no-print"
      >
        {navItems.map((item) => {
          const isActive = currentScreen === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setScreen(item.id)}
              aria-current={isActive ? 'page' : undefined}
              className={`flex flex-col items-center gap-0.5 p-1.5 rounded-lg text-[11px] font-medium transition ${
                isActive ? 'text-indigo-600 font-bold' : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              <div className="text-current">{item.icon}</div>
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </>
  );
};
