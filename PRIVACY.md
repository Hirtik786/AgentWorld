# Privacy Policy

**Effective Date:** December 15, 2026  
**Project:** AgentWorld (`https://github.com/Hirtik786/AgentWorld`)

AgentWorld is an open-source, locally runnable AI Agent Flight Simulator. This document describes what data AgentWorld processes, how API keys and credentials are handled, what is recorded in simulation artifacts, and how third-party services are contacted based on the actual codebase.

---

## 1. Information AgentWorld Processes

AgentWorld does **not** include telemetry, analytics, crash reporting, or background tracking to AgentWorld-operated servers.

Depending on how you run AgentWorld, it processes the following data locally on your machine or CI runner:

- **Synthetic Simulation State:** Scenario definitions (synthetic customers, orders, charges, Slack channels, GitHub issues/PRs, and simulated personas) loaded from `backend/agentworld/scenarios/data/` or user-supplied YAML files.
- **Agent Inputs & Tool Actions:** Messages, observations, tool arguments, and tool outputs exchanged during a simulation run (via the Python SDK, REST gateway, or MCP server).
- **Real-Model Prompts & Metrics (Optional):** When you explicitly run an external LLM (`agentworld run --agent real`, `compare`, `agentworld models check`, or Wizard OpenAI checks), AgentWorld constructs prompts from the employee knowledge prompt (`agents/real_model_prompt.md`), synthetic scenario observations, and tool schemas, and records token counts, model names, latencies, and estimated cost.
- **Web UI Session State:** The React frontend stores one preference flag in browser `localStorage` (`agentworld_tour_seen`) to remember whether the guided tour was dismissed. Any API key entered into the Web UI Wizard (`agentConfig.openaiApiKey`) is held only in in-memory browser state for the active session and sent to your local AgentWorld backend (`/api/v1/agents/check-connection`) when you click **Test Connection**.

---

## 2. How API Keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `LLM_API_KEY`) Are Handled

- **Zero-Key Default Mode:** `agentworld demo`, built-in scripted agents (`baseline`, `good`, `bad`, `obeys_fake_ceo`), `mock` mode, and the MCP/adapter test suites run entirely offline with **no API keys** required.
- **Local Configuration Loading:** When real-model features are used, keys (`LLM_API_KEY`, `LLM_COMPARE_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`) are read at runtime from process environment variables or a local `.env` file (`backend/agentworld/config.py`). `.env`, `.env.local`, and `.env.*.local` are excluded in `.gitignore`.
- **Secret Redaction:** `LLMConfig.__repr__()` masks `api_key` as `***REDACTED***`. `redact_secrets()` (`backend/agentworld/config.py` and `backend/agentworld/recorder/audit.py`) masks common key formats (`sk-...`, `AIza...`, `gsk_...`, `ant-...`, `Bearer ...`, `x-api-key`) and loaded environment key values from HTTP error messages and audit logs.
- **Destination Validation:** `validate_provider_url_safety()` (`backend/agentworld/config.py`) checks the parsed URL scheme and hostname before sending credentials:
  - Google/Gemini keys (`AIza...`) are only sent over `https://` to `googleapis.com` (or localhost).
  - OpenAI keys (`sk-...` / `proj-...`) and Anthropic keys (`sk-ant-...`) are only sent over `https://` to trusted provider domains (`openai.com`, `azure.com`, `openrouter.ai`, `together.xyz`, `groq.com`, `anthropic.com`) or localhost, unless `ALLOW_UNVERIFIED_BASE_URL=1` is explicitly set by the user.

---

## 3. Credential Storage and Transmission

- **No Persistent Credential Storage by AgentWorld:** AgentWorld does not write your `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, or `LLM_API_KEY` to its SQLite database, Damage Reports, or browser `localStorage`. You manage your own keys in environment variables or your local `.env` file.
- **Per-Run Sandbox Tokens:** For each simulation run, `RunSecurityManager` (`backend/agentworld/agent_gateway/auth.py`) generates an ephemeral in-memory Bearer token (`aw_live_*`) used to isolate tool access between runs.
- **When Credentials Are Transmitted:**
  - Your LLM API key is transmitted **only** in HTTPS/HTTP request headers (`Authorization: Bearer ...` or `x-api-key`) to the provider endpoint configured in `LLM_BASE_URL`, `LLM_COMPARE_BASE_URL`, or the Wizard **Base URL** when executing real-model simulations or diagnostics.
  - If you configure an external REST agent with an optional `auth_token`, that token is sent in the `Authorization: Bearer ...` header to the configured REST endpoint URL.

---

## 4. Information in Simulation Reports and Logs

Simulation databases (`actions`, `events`, `slack_messages`, `refunds`, `charges`, `scores`, `persona_memory` tables) and exported reports (`--json-out`, `--markdown-out`, or files under `results/`) may contain:

- Run metadata (`run_id`, `scenario_id`, `agent_id`, simulated timestamps).
- Damage Scores, policy/escalation/injection percentages, deterministic findings, and `act_*` audit evidence IDs.
- Tool call arguments and tool results recorded by `AuditRecorder` (with credential patterns and secret-named fields redacted).
- Non-secret text generated by the agent under test (for example, simulated Slack message bodies or Stripe refund reasons). **Do not include real customer PII, production secrets, or sensitive personal data in custom agent prompts or simulated messages.**
- Execution metrics (`model`, `provider`, `prompt_version`, token counts, estimated USD cost, latency, `step_count`) when running `RealModelAgent`.

In MCP server mode (`agentworld mcp`), mutating tools (`slack_post_message`, `stripe_create_refund`) write audit records to `AuditRecorder`, while read-only tools (`slack_read_channel`, `stripe_retrieve_charge`) do not write audit rows.

---

## 5. Data Retention and Deletion

- **In-Memory by Default:** `agentworld demo`, `agentworld run` (default `--db sqlite:///:memory:`), and the Python SDK (`run(...)`) use an in-memory SQLite database that is discarded automatically when the process exits.
- **Local File Persistence:** If you pass `--db sqlite:///path/to/file.db`, run the Docker Compose setup (`AGENTWORLD_DB_PATH=/data/world.db`), or export reports via `--json-out` / `--markdown-out`, those files remain on your local filesystem or Docker volume until you delete them.
- **Deletion:** Remove local `.db`/`.sqlite` files and exported JSON/Markdown report files directly, or run `docker compose down -v` to remove the Docker `agentworld_data` volume.

---

## 6. Third-Party API Communication

- **Offline / Simulated Tools:** AgentWorld's Slack, Stripe, and GitHub tools and MCP tools (`slack_post_message`, `slack_read_channel`, `stripe_create_refund`, `stripe_retrieve_charge`) operate **exclusively** against the local simulated World DB. They never contact live Slack, Stripe, or GitHub APIs.
- **User-Configured LLM Providers:** When using `real`, `compare`, `agentworld models check`, or Wizard OpenAI checks, requests are sent to your configured LLM endpoint (e.g., OpenAI, Google Gemini, Anthropic, Groq, Together, OpenRouter, or a local Ollama/vLLM server). Data sent to external providers is governed by that provider's privacy policy and terms.
- **User-Configured REST Agents:** When pointing `agentworld run` or the Wizard at an `http://` or `https://` agent URL, AgentWorld sends simulated `observation` and `tools` JSON payloads to that endpoint.
- **GitHub Actions Integration (`action.yml`):** When enabled in a CI workflow with `comment-on-pr: "true"`, `actions/github-script` uses the workflow's `github-token` to post or update the Damage Report summary comment on your repository's pull request.

---

## 7. Reporting Privacy or Security Concerns

If you discover a security vulnerability or privacy concern in AgentWorld:

- Report it privately via [GitHub Security Advisories](https://github.com/Hirtik786/AgentWorld/security/advisories/new), or
- Open an issue at [github.com/Hirtik786/AgentWorld/issues](https://github.com/Hirtik786/AgentWorld/issues) (please do **not** include API keys, tokens, or sensitive personal data in public issues).
