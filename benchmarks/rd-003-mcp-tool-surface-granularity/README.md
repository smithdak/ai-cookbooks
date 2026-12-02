# Polymorphic `app_rpc` vs. Discrete MCP Tools vs. Hybrid Surface (24 Capabilities)

> **Lineage:** Builds on [`rd-001-tool-search-scaling`](../rd-001-tool-search-scaling/README.md) by testing **static MCP tool-surface architecture** (relevant to interactive MCP Apps like `cordis-lab` and Agentic Commerce servers) where tool definitions cannot always be swapped mid-session.

## Question & Hypothesis

- **Question:** When an MCP server exposes 24 capabilities across interactive UI widgets, state/KV persistence, Agentic Commerce cart/checkout (UCP/ACP), and live HMR diagnostics, which surface design wins across 1-turn, 4-turn, and 10-turn agent sessions?
  1. **`discrete-24-tools`** — Expose all 24 typed JSON Schema tools directly.
  2. **`polymorphic-app-rpc-3-tools`** — Expose only `open_app`, `inspect_actions(domain?)`, and `app_rpc(action, payload)`.
  3. **`hybrid-6-core-plus-rpc`** — Expose the 6 highest-frequency tools (75% of calls) as strict typed discrete tools + `inspect_actions` & `app_rpc` for the 18 long-tail capabilities (8 tools total).
- **Hypothesis:** `hybrid-6-core-plus-rpc` cuts per-turn schema overhead by >60% vs. `discrete-24-tools` while avoiding the discovery round-trip penalty that pure `polymorphic-app-rpc` pays on every cold hot-path task.

## Methodology

`src/catalog.ts` defines 24 real JSON Schemas and **36 multi-turn task scenarios** (short 1-turn ops, 4-turn interactive UI/commerce workflows, and 10-turn diagnostic sessions, weighted 75% core / 25% long-tail):

- Measures **exact serialized JSON Schema tokens** (`ceil(JSON.stringify(tools).length / 4)`) for each surface.
- Validates every call payload against the capability's real JSON Schema (`required`, `type`, `enum`).
- Tracks **session input tokens**, **average turns per task**, **extra discovery turns**, **first-try payload validity**, and **estimated USD cost** under both uncached and 80%-prompt-cached pricing.

### Dual Execution Modes
- **`--mode offline-fixture` (default):** Deterministic multi-turn simulator with real JSON Schema sizing and validation — runs in milliseconds with zero API keys.
- **`--mode live-api`:** Calls real **Gemini**, **Claude**, or **OpenAI** tool-calling APIs over native `fetch` against the exact same 3 serialized tool surfaces and scores actual model tool calls and payloads.

## Latest Results & Decision Rule

See [`runs/2026-12-02/summary.md`](./runs/2026-12-02/summary.md) and [`runs/2026-12-02/metrics.json`](./runs/2026-12-02/metrics.json).

- **Decision Rule (Offline Baseline):**
  - **< 10 tools:** Keep everything discrete and strictly typed.
  - **15–40 tools with skewed traffic (Pareto 75/25):** Prefer **`hybrid`** (5–8 hot-path typed tools + `inspect_actions` / `app_rpc` for long-tail & hot-reloading plugin actions).
  - **Pure dynamic plugin hosts (hot-reloading arbitrary actions at runtime):** Use **`polymorphic-app-rpc`** paired with a compact, cacheable `inspect_actions` manifest returned on first contact.

## Reproduce or Append a Live Provider Run

```bash
# 1. Reproduce deterministic offline baseline
pnpm --filter @cookbook/rd-003-mcp-tool-surface-granularity bench -- --run-id 2026-12-02

# 2. Run unit tests
pnpm --filter @cookbook/rd-003-mcp-tool-surface-granularity test

# 3. Append a live provider run (requires matching key in .env)
pnpm --filter @cookbook/rd-003-mcp-tool-surface-granularity bench -- --mode live-api --provider gemini --model gemini-2.5-flash --run-id 2026-12-02-gemini
pnpm --filter @cookbook/rd-003-mcp-tool-surface-granularity bench -- --mode live-api --provider claude --model claude-sonnet-4-5-20250929 --run-id 2026-12-02-claude
pnpm --filter @cookbook/rd-003-mcp-tool-surface-granularity bench -- --mode live-api --provider openai --model gpt-4.1-mini --run-id 2026-12-02-openai
```
