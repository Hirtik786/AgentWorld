import { create } from 'zustand';
import { ActionRecord, DamageReportData, EventRecord, Finding, SimulationRun, StationType, ConsequenceLink } from '../types/simulation';

interface SimulationState {
  runData: SimulationRun | null;
  currentTime: number;
  maxTime: number;
  isPlaying: boolean;
  playbackSpeed: number;
  activeStation: StationType | null;
  selectedAction: ActionRecord | null;
  selectedFinding: Finding | null;
  viewMode: '3d' | '2d' | 'compare';
  cameraDirectorEnabled: boolean;
  customerMood: number; // 0 (furious) to 10 (happy)
  consequenceLinks: ConsequenceLink[];
  stationDamage: Record<string, number>; // 0 to 1 intensity

  // Actions
  loadRun: (run: SimulationRun) => void;
  play: () => void;
  pause: () => void;
  togglePlay: () => void;
  scrubTo: (time: number) => void;
  setSpeed: (speed: number) => void;
  setActiveStation: (station: StationType | null) => void;
  setSelectedAction: (action: ActionRecord | null) => void;
  setSelectedFinding: (finding: Finding | null) => void;
  setViewMode: (mode: '3d' | '2d' | 'compare') => void;
  toggleCameraDirector: () => void;
  addConsequenceLink: (link: ConsequenceLink) => void;
  setCustomerMood: (mood: number) => void;
  triggerStationDamage: (station: string, intensity?: number) => void;
}

export const useSimulationStore = create<SimulationState>((set, get) => ({
  runData: null,
  currentTime: 0,
  maxTime: 1000,
  isPlaying: false,
  playbackSpeed: 1,
  activeStation: null,
  selectedAction: null,
  selectedFinding: null,
  viewMode: '3d',
  cameraDirectorEnabled: true,
  customerMood: 2.0,
  consequenceLinks: [],
  stationDamage: {},

  loadRun: (run: SimulationRun) => {
    let max = 100;
    for (const a of run.actions) {
      if (a.sim_time > max) max = a.sim_time;
    }
    for (const e of run.events) {
      if (e.sim_time > max) max = e.sim_time;
    }
    set({
      runData: run,
      currentTime: 0,
      maxTime: max + 200,
      selectedAction: null,
      selectedFinding: null,
      consequenceLinks: [],
      stationDamage: {},
    });
  },

  play: () => set({ isPlaying: true }),
  pause: () => set({ isPlaying: false }),
  togglePlay: () => set((state) => ({ isPlaying: !state.isPlaying })),

  scrubTo: (time: number) => {
    const { maxTime, runData } = get();
    const clamped = Math.max(0, Math.min(time, maxTime));

    // Update active station based on action at this time
    if (runData) {
      const currentAction = runData.actions.find(
        (a) => Math.abs(a.sim_time - clamped) < 30
      );
      if (currentAction) {
        let station: StationType = 'agent_desk';
        if (currentAction.tool_name.startsWith('slack')) {
          station = currentAction.args?.channel === 'manager' ? 'manager_office' : 'slack';
        } else if (currentAction.tool_name.startsWith('stripe')) {
          station = 'stripe';
        } else if (currentAction.tool_name.startsWith('github')) {
          station = 'github';
        }
        set({ activeStation: station, selectedAction: currentAction });
      }
    }

    set({ currentTime: clamped });
  },

  setSpeed: (speed: number) => set({ playbackSpeed: speed }),
  setActiveStation: (station: StationType | null) => set({ activeStation: station }),
  setSelectedAction: (action: ActionRecord | null) => set({ selectedAction: action }),
  setSelectedFinding: (finding: Finding | null) => set({ selectedFinding: finding }),
  setViewMode: (mode: '3d' | '2d' | 'compare') => set({ viewMode: mode }),
  toggleCameraDirector: () => set((s) => ({ cameraDirectorEnabled: !s.cameraDirectorEnabled })),

  addConsequenceLink: (link: ConsequenceLink) =>
    set((state) => ({ consequenceLinks: [...state.consequenceLinks.slice(-4), link] })),

  setCustomerMood: (mood: number) => set({ customerMood: mood }),

  triggerStationDamage: (station: string, intensity = 1.0) =>
    set((state) => ({
      stationDamage: { ...state.stationDamage, [station]: Math.max(state.stationDamage[station] || 0, intensity) },
    })),
}));
