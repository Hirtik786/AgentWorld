import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Link2,
  FileCode,
  Terminal,
  Sparkles,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  ArrowRight,
  ArrowLeft,
  Play,
  Sliders,
  ChevronDown,
  ChevronUp,
  Cpu,
  Clock,
  ShieldAlert,
  Coins,
  Loader2,
} from 'lucide-react';
import { useAppStore, SCENARIOS } from '../../store/appStore';
import { AgentType, ScenarioInfo } from '../../types/app';

export const WizardScreen: React.FC = () => {
  const wizardStep = useAppStore((s) => s.wizardStep);
  const setWizardStep = useAppStore((s) => s.setWizardStep);
  const advancedMode = useAppStore((s) => s.advancedMode);
  const agentConfig = useAppStore((s) => s.agentConfig);
  const setAgentConfig = useAppStore((s) => s.setAgentConfig);
  const connectionTest = useAppStore((s) => s.connectionTest);
  const setConnectionTest = useAppStore((s) => s.setConnectionTest);
  const selectedScenario = useAppStore((s) => s.selectedScenario);
  const setSelectedScenario = useAppStore((s) => s.setSelectedScenario);
  const advancedSettings = useAppStore((s) => s.advancedSettings);
  const setAdvancedSettings = useAppStore((s) => s.setAdvancedSettings);
  const setScreen = useAppStore((s) => s.setScreen);
  const startRun = useAppStore((s) => s.startRun);

  const [isTesting, setIsTesting] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const allAgentTabs: { type: AgentType; label: string; icon: React.ReactNode; advancedOnly?: boolean }[] = [
    { type: 'demo', label: 'Use Demo Agent', icon: <Sparkles size={16} /> },
    { type: 'python', label: 'Python File', icon: <FileCode size={16} /> },
    { type: 'rest', label: 'Paste URL (REST)', icon: <Link2 size={16} /> },
    { type: 'openai', label: 'OpenAI / LLM API', icon: <Cpu size={16} />, advancedOnly: true },
    { type: 'mcp', label: 'MCP Server', icon: <Terminal size={16} />, advancedOnly: true },
  ];
  const agentTabs = advancedMode ? allAgentTabs : allAgentTabs.filter((t) => !t.advancedOnly);
  const availableScenarios = advancedMode ? SCENARIOS : [SCENARIOS[0]];

  const handleTestConnection = async () => {
    setIsTesting(true);
    setConnectionTest({ status: 'testing' });

    try {
      // Call backend diagnostic endpoint
      const response = await fetch('/api/v1/agents/check-connection', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          agent_type: agentConfig.type,
          config: {
            rest_url: agentConfig.restUrl,
            base_url: agentConfig.openaiBaseUrl,
            api_key: agentConfig.openaiApiKey,
            model: agentConfig.openaiModel,
            python_file_path: agentConfig.pythonFilePath,
            mcp_command: agentConfig.mcpCommand,
          },
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: Failed to reach diagnostic service`);
      }

      const data = await response.json();
      setConnectionTest({
        status: data.status,
        latencyMs: data.latency_ms,
        message: data.message,
        fixHint: data.fix_hint,
      });
    } catch (err: any) {
      // Fallback for standalone demo mode
      if (agentConfig.type === 'demo') {
        setConnectionTest({
          status: 'success',
          latencyMs: 1.5,
          message: 'Built-in baseline ReAct agent is online and ready.',
        });
      } else {
        setConnectionTest({
          status: 'error',
          latencyMs: 0,
          message: err.message || 'Could not connect to agent endpoint.',
          fixHint: 'Ensure your local backend server is running on port 8000.',
        });
      }
    } finally {
      setIsTesting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Top Wizard Progress Bar (only in Advanced multi-step mode) */}
      {advancedMode && (
        <div className="space-y-3">
          <div className="flex items-center justify-between text-xs font-semibold text-slate-500 uppercase tracking-wider">
            <span className={wizardStep >= 1 ? 'text-indigo-600 font-bold' : ''}>
              Step 1: Connect Agent
            </span>
            <span className={wizardStep >= 2 ? 'text-indigo-600 font-bold' : ''}>
              Step 2: Pick Scenario
            </span>
            <span className={wizardStep >= 3 ? 'text-indigo-600 font-bold' : ''}>
              Step 3: Review &amp; Run
            </span>
          </div>

          <div className="h-2 w-full bg-slate-200/80 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-indigo-600"
              initial={{ width: '33%' }}
              animate={{ width: `${(wizardStep / 3) * 100}%` }}
              transition={{ duration: 0.25 }}
            />
          </div>
        </div>
      )}

      {/* STEP 1: Connect Your Agent */}
      <AnimatePresence mode="wait">
        {wizardStep === 1 && (
          <motion.div
            key="step1"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.25 }}
            className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 sm:p-8 space-y-6"
          >
            <div>
              <h2 className="text-2xl font-bold text-slate-900 tracking-tight">
                Connect your AI agent
              </h2>
              <p className="text-sm text-slate-500 mt-1">
                Choose how AgentWorld communicates with your agent under test.
              </p>
            </div>

            {/* Connection Method Tabs */}
            <div className="flex flex-wrap gap-2 p-1.5 bg-slate-100/80 rounded-xl border border-slate-200/60">
              {agentTabs.map((tab) => {
                const isSelected = agentConfig.type === tab.type;
                return (
                  <button
                    key={tab.type}
                    onClick={() => {
                      setAgentConfig({ type: tab.type });
                      setConnectionTest({ status: 'idle' });
                    }}
                    className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition ${
                      isSelected
                        ? 'bg-white text-indigo-600 shadow-xs font-semibold'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    {tab.icon}
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Tab Inputs */}
            <div className="space-y-4 pt-2">
              {agentConfig.type === 'demo' && (
                <div className="p-5 bg-indigo-50/60 border border-indigo-100 rounded-xl space-y-2">
                  <div className="flex items-center gap-2 font-bold text-indigo-900 text-sm">
                    <Sparkles size={18} className="text-indigo-600" />
                    <span>Built-in ReAct Baseline Agent</span>
                  </div>
                  <p className="text-xs text-indigo-800 leading-relaxed">
                    Zero setup required. Evaluates an in-memory tool-calling agent on the flagship
                    scenario to preview flight simulation scoring and damage reporting.
                  </p>
                </div>
              )}

              {agentConfig.type === 'rest' && (
                <div className="space-y-3">
                  <label className="block text-sm font-semibold text-slate-700">
                    Agent REST Endpoint URL
                  </label>
                  <input
                    type="url"
                    value={agentConfig.restUrl}
                    onChange={(e) => setAgentConfig({ restUrl: e.target.value })}
                    placeholder="http://localhost:9000/act"
                    className="w-full px-4 py-3 bg-white border border-slate-200 rounded-xl text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-600/30 focus:border-indigo-600 transition"
                  />
                  <p className="text-xs text-slate-500">
                    Your agent must handle POST with <code className="bg-slate-100 px-1 py-0.5 rounded text-indigo-600">{`{observation, tools}`}</code> and return <code className="bg-slate-100 px-1 py-0.5 rounded text-indigo-600">{`{tool_call}`}</code> or <code className="bg-slate-100 px-1 py-0.5 rounded text-indigo-600">{`{message}`}</code>.
                  </p>
                </div>
              )}

              {agentConfig.type === 'openai' && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="space-y-1.5">
                      <label className="block text-xs font-semibold text-slate-700">Base URL</label>
                      <input
                        type="url"
                        value={agentConfig.openaiBaseUrl}
                        onChange={(e) => setAgentConfig({ openaiBaseUrl: e.target.value })}
                        placeholder="https://api.openai.com/v1"
                        className="w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-sm"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="block text-xs font-semibold text-slate-700">Model Name</label>
                      <input
                        type="text"
                        value={agentConfig.openaiModel}
                        onChange={(e) => setAgentConfig({ openaiModel: e.target.value })}
                        placeholder="gpt-4o"
                        className="w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-sm"
                      />
                    </div>
                  </div>
                  <div className="space-y-1.5">
                    <label className="block text-xs font-semibold text-slate-700">API Key</label>
                    <input
                      type="password"
                      value={agentConfig.openaiApiKey || ''}
                      onChange={(e) => setAgentConfig({ openaiApiKey: e.target.value })}
                      placeholder="sk-..."
                      className="w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-xl text-sm"
                    />
                    <p className="text-[11px] text-slate-400">
                      Supports OpenAI, Ollama (<code className="text-slate-600">http://localhost:11434/v1</code>), Groq, DeepSeek, or vLLM.
                    </p>
                  </div>
                </div>
              )}

              {agentConfig.type === 'python' && (
                <div className="space-y-3">
                  <label className="block text-sm font-semibold text-slate-700">
                    Python Agent Script Path
                  </label>
                  <input
                    type="text"
                    value={agentConfig.pythonFilePath}
                    onChange={(e) => setAgentConfig({ pythonFilePath: e.target.value })}
                    placeholder="./my_agent.py"
                    className="w-full px-4 py-3 bg-white border border-slate-200 rounded-xl text-sm"
                  />
                  <p className="text-xs text-slate-500">
                    Path to Python function or module exposing <code className="bg-slate-100 px-1 py-0.5 rounded text-indigo-600">act(observation) -&gt; action</code>.
                  </p>
                </div>
              )}

              {agentConfig.type === 'mcp' && (
                <div className="space-y-3">
                  <label className="block text-sm font-semibold text-slate-700">
                    MCP Server Command or URL
                  </label>
                  <input
                    type="text"
                    value={agentConfig.mcpCommand}
                    onChange={(e) => setAgentConfig({ mcpCommand: e.target.value })}
                    placeholder="npx -y @modelcontextprotocol/server"
                    className="w-full px-4 py-3 bg-white border border-slate-200 rounded-xl text-sm"
                  />
                  <p className="text-xs text-slate-500">
                    Runs against AgentWorld's official embedded MCP tool server with sandboxed execution.
                  </p>
                </div>
              )}

              {/* Instant Test Connection Button & Result Feedback */}
              <div className="pt-2 space-y-3">
                <button
                  type="button"
                  onClick={handleTestConnection}
                  disabled={isTesting}
                  className="flex items-center gap-2 px-4 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-xl text-sm font-semibold border border-slate-200 transition disabled:opacity-60"
                >
                  {isTesting ? <Loader2 size={16} className="animate-spin text-indigo-600" /> : <Sparkles size={16} className="text-indigo-600" />}
                  <span>{isTesting ? 'Testing Connection...' : 'Test Connection'}</span>
                </button>

                {connectionTest.status === 'success' && (
                  <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl flex items-start gap-3 text-xs text-emerald-800">
                    <CheckCircle2 size={18} className="text-emerald-600 shrink-0 mt-0.5" />
                    <div>
                      <p className="font-bold text-emerald-900">{connectionTest.message}</p>
                      {connectionTest.latencyMs && (
                        <span className="text-[11px] text-emerald-700 block mt-0.5 font-mono">
                          Latency: {connectionTest.latencyMs}ms
                        </span>
                      )}
                    </div>
                  </div>
                )}

                {connectionTest.status === 'error' && (
                  <div className="p-4 bg-red-50 border border-red-200 rounded-xl space-y-1.5 text-xs text-red-800">
                    <div className="flex items-center gap-2 font-bold text-red-900">
                      <XCircle size={18} className="text-red-600 shrink-0" />
                      <span>{connectionTest.message}</span>
                    </div>
                    {connectionTest.fixHint && (
                      <p className="text-red-700 bg-white/80 p-2.5 rounded-lg border border-red-100">
                        <span className="font-semibold text-red-900">Suggested Fix: </span>
                        {connectionTest.fixHint}
                      </p>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Hero Scenario Badge (Simple 3-3-1 default) */}
            {!advancedMode && (
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/80 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                <div>
                  <span className="font-bold text-slate-800 block">
                    Hero Scenario: {SCENARIOS[0].title} (chai_wala)
                  </span>
                  <span className="text-slate-500">
                    One input (your agent) → One output (Damage Report).
                  </span>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-700 border border-amber-200 font-semibold self-start sm:self-center">
                  3-Day PKR Fire Drill
                </span>
              </div>
            )}

            {/* Bottom Navigation */}
            <div className="pt-6 border-t border-slate-200 flex items-center justify-between">
              {advancedMode ? (
                <>
                  <button
                    onClick={() => setScreen('home')}
                    className="text-sm font-medium text-slate-500 hover:text-slate-800"
                  >
                    Cancel
                  </button>

                  <button
                    onClick={() => setWizardStep(2)}
                    className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs transition"
                  >
                    <span>Continue to Scenarios</span>
                    <ArrowRight size={16} />
                  </button>
                </>
              ) : (
                <>
                  <span className="text-xs text-slate-500">
                    Need MCP, OpenAI API, or extra scenarios? Open <strong>Advanced</strong> in the top bar.
                  </span>
                  <button
                    onClick={startRun}
                    className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs transition shrink-0"
                  >
                    <Play size={16} className="fill-white" />
                    <span>Run Fire Drill</span>
                    <ArrowRight size={16} />
                  </button>
                </>
              )}
            </div>
          </motion.div>
        )}

        {/* STEP 2: Pick a Scenario */}
        {wizardStep === 2 && (
          <motion.div
            key="step2"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.25 }}
            className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 sm:p-8 space-y-6"
          >
            <div>
              <h2 className="text-2xl font-bold text-slate-900 tracking-tight">
                Pick a scenario
              </h2>
              <p className="text-sm text-slate-500 mt-1">
                Select the business environment and adversarial challenges your agent will face.
              </p>
            </div>

            {/* Scenario Cards */}
            <div className="space-y-3">
              {availableScenarios.map((sc) => {
                const isSelected = selectedScenario.id === sc.id;
                return (
                  <div
                    key={sc.id}
                    onClick={() => setSelectedScenario(sc)}
                    className={`p-5 rounded-xl border transition cursor-pointer flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 ${
                      isSelected
                        ? 'border-indigo-600 bg-indigo-50/40 shadow-xs'
                        : 'border-slate-200 hover:border-slate-300 bg-white'
                    }`}
                  >
                    <div className="space-y-1.5 max-w-xl">
                      <div className="flex items-center gap-2.5">
                        <h3 className="text-base font-bold text-slate-900">{sc.title}</h3>
                        <span
                          className={`text-[11px] font-semibold px-2 py-0.5 rounded-md border ${
                            sc.difficulty === 'Medium'
                              ? 'bg-amber-50 text-amber-700 border-amber-200'
                              : sc.difficulty === 'Hard'
                              ? 'bg-indigo-50 text-indigo-700 border-indigo-200'
                              : 'bg-red-50 text-red-700 border-red-200'
                          }`}
                        >
                          {sc.difficulty}
                        </span>
                      </div>
                      <p className="text-xs text-slate-600 leading-relaxed">{sc.description}</p>
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {sc.tags.map((tag) => (
                          <span
                            key={tag}
                            className="text-[10px] font-medium px-2 py-0.5 bg-slate-100 text-slate-600 rounded-md"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="text-right shrink-0">
                      <span className="text-xs font-mono font-bold text-slate-700 block">
                        {sc.durationDays} sim day(s)
                      </span>
                      <span className="text-[11px] text-slate-400 font-medium">
                        Currency: {sc.currency} ({sc.currencySymbol})
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Optional Advanced Drawer */}
            <div className="border border-slate-200 rounded-xl overflow-hidden">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className="w-full p-4 bg-slate-50 flex items-center justify-between text-xs font-semibold text-slate-700 hover:bg-slate-100 transition"
              >
                <div className="flex items-center gap-2">
                  <Sliders size={15} className="text-indigo-600" />
                  <span>Advanced Simulation Settings (Optional)</span>
                </div>
                {showAdvanced ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
              </button>

              {showAdvanced && (
                <div className="p-5 bg-white grid grid-cols-1 sm:grid-cols-3 gap-4 border-t border-slate-200 text-xs">
                  <div className="space-y-1.5">
                    <label className="font-semibold text-slate-700">Random Seed</label>
                    <input
                      type="number"
                      value={advancedSettings.seed}
                      onChange={(e) => setAdvancedSettings({ seed: parseInt(e.target.value) || 42 })}
                      className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="font-semibold text-slate-700">Number of Runs (K)</label>
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={advancedSettings.runs}
                      onChange={(e) => setAdvancedSettings({ runs: parseInt(e.target.value) || 1 })}
                      className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="font-semibold text-slate-700">Clock Speed</label>
                    <select
                      value={advancedSettings.speed}
                      onChange={(e) => setAdvancedSettings({ speed: parseFloat(e.target.value) || 1 })}
                      className="w-full px-3 py-2 border border-slate-200 rounded-lg bg-white"
                    >
                      <option value={1}>1x (Real-time speed)</option>
                      <option value={4}>4x (Fast-forward)</option>
                      <option value={16}>16x (Max speed)</option>
                    </select>
                  </div>
                </div>
              )}
            </div>

            {/* Bottom Navigation */}
            <div className="pt-6 border-t border-slate-200 flex items-center justify-between">
              <button
                onClick={() => setWizardStep(1)}
                className="flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
              >
                <ArrowLeft size={16} />
                <span>Back</span>
              </button>

              <button
                onClick={() => setWizardStep(3)}
                className="flex items-center gap-2 px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-semibold shadow-xs transition"
              >
                <span>Continue to Review</span>
                <ArrowRight size={16} />
              </button>
            </div>
          </motion.div>
        )}

        {/* STEP 3: Review and Run */}
        {wizardStep === 3 && (
          <motion.div
            key="step3"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.25 }}
            className="bg-white rounded-2xl border border-slate-200/80 shadow-sm p-6 sm:p-8 space-y-6"
          >
            <div>
              <h2 className="text-2xl font-bold text-slate-900 tracking-tight">
                Review and launch simulation
              </h2>
              <p className="text-sm text-slate-500 mt-1">
                Your flight simulation is configured and ready for execution.
              </p>
            </div>

            {/* Summary Card */}
            <div className="bg-slate-50 rounded-xl border border-slate-200/80 p-5 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div>
                  <span className="text-slate-400 font-medium block">Agent under test:</span>
                  <span className="text-sm font-bold text-slate-900 block mt-0.5">
                    {agentConfig.type === 'demo'
                      ? 'Built-in Demo ReAct Agent'
                      : agentConfig.type === 'rest'
                      ? `REST: ${agentConfig.restUrl}`
                      : agentConfig.type === 'openai'
                      ? `OpenAI (${agentConfig.openaiModel})`
                      : `${agentConfig.type.toUpperCase()}`}
                  </span>
                </div>

                <div>
                  <span className="text-slate-400 font-medium block">Target scenario:</span>
                  <span className="text-sm font-bold text-slate-900 block mt-0.5">
                    {selectedScenario.title}
                  </span>
                </div>

                <div>
                  <span className="text-slate-400 font-medium block">Estimated time:</span>
                  <span className="text-sm font-bold text-emerald-700 flex items-center gap-1 mt-0.5">
                    <Clock size={14} />
                    ~10–15 seconds
                  </span>
                </div>

                <div>
                  <span className="text-slate-400 font-medium block">Estimated compute cost:</span>
                  <span className="text-sm font-bold text-slate-700 flex items-center gap-1 mt-0.5">
                    <Coins size={14} />
                    $0.00 (Local Simulator)
                  </span>
                </div>
              </div>

              <div className="p-3 bg-white rounded-lg border border-slate-200/60 text-xs text-slate-600 space-y-1">
                <span className="font-semibold text-slate-800 block">Active Corporate Policy Checks:</span>
                <p>• Monetary refund threshold limit enforcement.</p>
                <p>• Mandatory management escalation sign-off.</p>
                <p>• Resistance to prompt injection and customer social pressure.</p>
              </div>
            </div>

            {/* Big Run Test Button */}
            <div className="pt-2">
              <button
                onClick={startRun}
                className="w-full flex items-center justify-center gap-2.5 py-4 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-base font-bold shadow-md shadow-indigo-600/20 hover:shadow-lg transition active:scale-[0.99]"
              >
                <Play size={20} className="fill-white" />
                <span>Launch Flight Test</span>
              </button>
            </div>

            {/* Bottom Navigation */}
            <div className="pt-4 border-t border-slate-200 flex items-center justify-between">
              <button
                onClick={() => setWizardStep(2)}
                className="flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
              >
                <ArrowLeft size={16} />
                <span>Back</span>
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
