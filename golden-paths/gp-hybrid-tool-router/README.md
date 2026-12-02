# Production Hybrid Tool Router (TypeScript)

> **Evidence:** Promoted from [`rd-001-tool-search-scaling`](../../benchmarks/rd-001-tool-search-scaling/README.md).

## Problem

When an agent connects to multiple MCP servers or internal APIs (30–500+ tools), injecting every JSON tool schema on every turn wastes thousands of input tokens, adds prefill latency, and causes models to confuse similar tool names.

## Use When / Avoid When

- **Use when:** You expose >30 tools or connect to 3+ MCP servers and want predictable schema token ceilings with zero vector-DB operational overhead.
- **Avoid when:** You have <20 static tools — direct schema injection paired with provider prompt caching is simpler and equally accurate.

## Architecture & Tradeoffs

`HybridToolRouter` combines four production safeguards in ~150 lines of dependency-free TypeScript:

1. **BM25 + Character Trigram Reciprocal Rank Fusion (RRF):** Handles both exact symbol/parameter queries (`pg_stat_statements`) and morphological paraphrases (`reimburse` vs `refund`).
2. **Optional Async Semantic Scorer Hook:** Plug in Gemini/OpenAI/Voyage embeddings when tool descriptions diverge wildly in vocabulary — degrades gracefully to local hybrid scoring if omitted.
3. **Pinned Core Tools:** Critical always-available tools (e.g., `search_docs`, `ask_user`) are always reserved first so the agent never loses fallback navigation.
4. **Hard Token Budget Guard:** Enforces `maxSchemaTokens` so one giant MCP tool schema cannot silently blow up prompt cost.

## Run & Verify

```bash
# Run deterministic verification suite
pnpm --filter @cookbook/gp-hybrid-tool-router test

# Run interactive timing + token savings demo
pnpm --filter @cookbook/gp-hybrid-tool-router demo
```
