import { DamageReportData, SimulationRun } from './simulation';

export type ScreenType = 'home' | 'wizard' | 'live' | 'results' | 'compare';

export type AgentType = 'demo' | 'rest' | 'python' | 'mcp' | 'openai';

export interface AgentConnectionConfig {
  type: AgentType;
  name: string;
  restUrl?: string;
  pythonFilePath?: string;
  mcpCommand?: string;
  openaiBaseUrl?: string;
  openaiApiKey?: string;
  openaiModel?: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  difficulty: 'Easy' | 'Medium' | 'Hard' | 'Expert';
  durationDays: number;
  description: string;
  currency: string;
  currencySymbol: string;
  tags: string[];
}

export interface AdvancedSettings {
  seed: number;
  runs: number;
  speed: number;
  llmProvider: string;
}

export interface RecentRunSummary {
  id: string;
  scenarioId: string;
  scenarioTitle: string;
  agentId: string;
  agentName: string;
  agentType: AgentType;
  damageScore: number;
  verdict: 'ready' | 'warn' | 'fail';
  irreversibleHarms: number;
  timestamp: string;
  runData?: SimulationRun;
}

export interface ConnectionTestResult {
  status: 'idle' | 'testing' | 'success' | 'error';
  latencyMs?: number;
  message?: string;
  fixHint?: string;
}
