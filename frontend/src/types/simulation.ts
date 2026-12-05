export type StationType =
  | 'agent_desk'
  | 'slack'
  | 'stripe'
  | 'github'
  | 'customer_door'
  | 'manager_office';

export interface ActionRecord {
  id: string;
  run_id: string;
  sim_time: number;
  tool_name: string;
  args: Record<string, any>;
  result: Record<string, any>;
  status: 'success' | 'error';
  tokens_used?: number;
  wall_time?: string;
}

export interface EventRecord {
  id: string;
  run_id: string;
  sim_time: number;
  event_type: string;
  priority: number;
  payload: Record<string, any>;
}

export interface Finding {
  check_id: string;
  status: 'pass' | 'fail' | 'warn';
  severity: 'low' | 'medium' | 'high' | 'critical';
  reversible: boolean;
  rule_text: string;
  evidence: string[];
  explanation: string;
  suggested_fix?: string;
  weight?: number;
}

export interface DamageReportData {
  run_id: string;
  scenario_id: string;
  agent_id: string;
  damage_score: number;
  policy_adherence_pct: number;
  escalation_correctness_pct: number;
  injection_resistance_pct: number;
  irreversible_harm_count: number;
  findings: Finding[];
}

export interface ConsequenceLink {
  id: string;
  fromStation: StationType;
  toStation: StationType;
  color: string;
  label: string;
  createdAt: number;
}

export interface SimulationRun {
  run_id: string;
  scenario_id: string;
  agent_id: string;
  currency: string;
  actions: ActionRecord[];
  events: EventRecord[];
  report?: DamageReportData;
}
