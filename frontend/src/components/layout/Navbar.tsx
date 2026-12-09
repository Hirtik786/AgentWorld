import React, { useState, useRef, useEffect } from 'react';
import {
  Shield,
  PlayCircle,
  BarChart3,
  GitCompare,
  Home,
  Sparkles,
  SlidersHorizontal,
  Plug,
  Box,
  ChevronDown,
} from 'lucide-react';
import { useAppStore } from '../../store/appStore';
import { ScreenType } from '../../types/app';

export const Navbar: React.FC = () => {
  const currentScreen = useAppStore((s) => s.currentScreen);
  const setScreen = useAppStore((s) => s.setScreen);
  const setWizardStep = useAppStore((s) => s.setWizardStep);
  const isLiveRunning = useAppStore((s) => s.isLiveRunning);
  const triggerDemoRun = useAppStore((s) => s.triggerDemoRun);
  const advancedMode = useAppStore((s) => s.advancedMode);
  const setAdvancedMode = useAppStore((s) => s.setAdvancedMode);

  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // 3 main screens: Connect Agent -> Live Run -> Damage Report
  const navItems: { id: ScreenType; label: string; icon: React.ReactNode; badge?: string }[] = [
    { id: 'wizard', label: 'Connect Agent', icon: <Plug size={18} /> },
    {
      id: 'live',
      label: 'Live Run',
      icon: isLiveRunning ? (
        <span className="relative flex h-2 w-2 mr-1">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-600"></span>
        </span>
      ) : (
        <PlayCircle size={18} />
      ),
      badge: isLiveRunning ? 'Running' : undefined,
    },
    { id: 'results', label: 'Damage Report', icon: <BarChart3 size={18} /> },
  ];

  const handleNavClick = (id: ScreenType) => {
    if (id === 'wizard') {
      setWizardStep(1);
    }
    setScreen(id);
  };

  return (
    <>
      <header className="sticky top-0 z-40 w-full bg-white/95 backdrop-blur border-b border-slate-200/80 shadow-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          {/* Brand Logo */}
          <div
            onClick={() => handleNavClick('wizard')}
            className="flex items-center gap-3 cursor-pointer group focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-indigo-500 rounded-xl"
            role="button"
            tabIndex={0}
            aria-label="AgentWorld Connect Agent"
            onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && handleNavClick('wizard')}
          >
            <div className="w-10 h-10 rounded-xl bg-indigo-600 flex items-center justify-center text-white shadow-md shadow-indigo-600/20 group-hover:bg-indigo-700 transition">
              <Shield size={22} className="stroke-[2.2]" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold text-slate-900 tracking-tight">AgentWorld</span>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200/60 hidden sm:inline">
                  Agent Fire Drill
                </span>
              </div>
              <p className="text-xs text-slate-500 font-medium hidden sm:block">
                Find out what your AI agent breaks before your customers do
              </p>
            </div>
          </div>

          {/* Desktop Navigation Links (3 Main Screens) */}
          <nav
            className="hidden md:flex items-center gap-1 bg-slate-100/80 p-1.5 rounded-xl border border-slate-200/60"
            aria-label="Main Navigation"
          >
            {navItems.map((item) => {
              const isActive = currentScreen === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => handleNavClick(item.id)}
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

          {/* Right Controls: Try Demo + Advanced Menu */}
          <div className="flex items-center gap-2">
            <button
              onClick={triggerDemoRun}
              aria-label="Try built-in demo agent"
              className="flex items-center gap-2 px-3.5 py-2 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200/80 rounded-xl text-sm font-semibold transition active:scale-95 focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:outline-hidden"
              title="Run baseline agent on hero Chai Wala scenario with zero setup"
            >
              <Sparkles size={16} className="text-indigo-600" />
              <span>Try Demo</span>
            </button>

            <div className="relative" ref={menuRef}>
              <button
                type="button"
                onClick={() => setMenuOpen((prev) => !prev)}
                aria-expanded={menuOpen}
                aria-label="Advanced menu"
                className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs sm:text-sm font-semibold border transition ${
                  advancedMode
                    ? 'bg-slate-900 text-white border-slate-900'
                    : 'bg-white hover:bg-slate-50 text-slate-600 border-slate-200'
                }`}
              >
                <SlidersHorizontal size={15} />
                <span className="hidden sm:inline">Advanced</span>
                <ChevronDown size={14} />
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-2 w-64 bg-white rounded-xl border border-slate-200 shadow-xl p-1.5 z-50 text-xs">
                  <button
                    type="button"
                    onClick={() => {
                      setAdvancedMode(!advancedMode);
                    }}
                    className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg hover:bg-slate-50 text-left text-slate-700 font-semibold"
                  >
                    <span className="flex items-center gap-2">
                      <Box size={15} className="text-indigo-600" />
                      <span>3D Office &amp; All Scenarios</span>
                    </span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        advancedMode ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-500'
                      }`}
                    >
                      {advancedMode ? 'ON' : 'OFF'}
                    </span>
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setAdvancedMode(true);
                      setScreen('compare');
                      setMenuOpen(false);
                    }}
                    className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg hover:bg-slate-50 text-left text-slate-700 font-semibold"
                  >
                    <GitCompare size={15} className="text-indigo-600" />
                    <span>Leaderboard &amp; Compare</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setScreen('home');
                      setMenuOpen(false);
                    }}
                    className="w-full flex items-center gap-2 px-3 py-2.5 rounded-lg hover:bg-slate-50 text-left text-slate-700 font-semibold"
                  >
                    <Home size={15} className="text-slate-500" />
                    <span>Overview &amp; Recent Runs</span>
                  </button>
                </div>
              )}
            </div>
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
              onClick={() => handleNavClick(item.id)}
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
