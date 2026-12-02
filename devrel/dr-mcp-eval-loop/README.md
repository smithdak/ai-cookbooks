# Build an Automated Eval Loop for Your MCP Tool Catalog in 15 Minutes

## Why This Matters

Most MCP server bugs aren't crashes — they're **silent tool-selection regressions**. Rename one parameter or soften one tool description, and suddenly your agent picks the wrong tool 15% of the time without a single unit test failing.

This guide shows how to add a deterministic, zero-cost tool-catalog eval gate to your CI pipeline in 15 minutes, built directly on the findings in [`rd-001-tool-search-scaling`](../../benchmarks/rd-001-tool-search-scaling/README.md) and the router in [`gp-hybrid-tool-router`](../../golden-paths/gp-hybrid-tool-router/README.md).

## Learning Objectives

- **Terminal Learning Objective (TLO):** Ship a CI-ready eval script that fails pull requests when tool description edits regress candidate recall or blow past your schema token budget.
- **Enabling Learning Objectives (ELOs):**
  1. Model your MCP tool manifest and golden prompt assertions as versioned JSON/TS fixtures.
  2. Measure recall, latency, and schema token overhead in a standardized `MetricsEnvelope`.
  3. Inspect committed benchmark output in Python (`walkthrough.ipynb`) or strip it cleanly for AI review via `registry_cli.py strip-nb`.

## Quickstart

```bash
# Run the eval loop from repo root
pnpm --filter @cookbook/dr-mcp-eval-loop eval

# Run CI regression test assertions
pnpm --filter @cookbook/dr-mcp-eval-loop test
```

## Walkthrough

### 1. Define Your Golden Tool Assertions

In [`src/eval_loop.ts`](./src/eval_loop.ts), each eval case maps a realistic user prompt to the exact MCP tool name expected inside the top-k candidate set, plus a hard per-tool description token budget.

### 2. Gate Pull Requests on Two Numbers

Instead of only checking accuracy, assert both:
- **`pass_rate >= 0.95`** (recall stays above your quality floor)
- **`avg_input_tokens <= budget`** (schema bloat cannot sneak into production)

### 3. Inspect Results Visually or With Coding Agents

Open [`walkthrough.ipynb`](./walkthrough.ipynb) to inspect the committed R&D metrics from `rd-001-tool-search-scaling` directly on GitHub, or convert it to clean markdown before sending to a coding agent:

```bash
uv run python tools/registry_cli.py strip-nb devrel/dr-mcp-eval-loop/walkthrough.ipynb --include-text-outputs
```

## Next Steps

1. Swap `FIXTURE_MANIFEST` in `src/eval_loop.ts` with live tool definitions exported from your MCP server's `tools/list` response.
2. Add a nightly live-LLM tier that scores actual end-to-end tool calls across Gemini, Claude, and OpenAI using the same `MetricsEnvelope` schema.
3. Promote winning prompt/schema configurations into your own `golden-paths/` recipe.
