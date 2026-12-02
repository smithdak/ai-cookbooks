# AI Cookbooks & Engineering Registry

A **polyglot (TypeScript + Python), model-agnostic** repository unifying three compounding tracks under one typed registry:

1. **Golden Paths (`golden-paths/`)** — Canonical, smoke-tested production patterns backed by R&D evidence.
2. **Compound Benchmarks & R&D Log (`benchmarks/`)** — Reproducible experiments with standardized `runs/*/metrics.json` envelopes and an auto-generated [LEDGER.md](./benchmarks/LEDGER.md).
3. **DevRel Guides (`devrel/`)** — Problem-first external walkthroughs, quickstarts, and notebooks.

Every recipe owns a co-located `recipe.yaml`. Running `pnpm registry:build` deterministically compiles:
- [`registry.yaml`](./registry.yaml) — Human-readable catalog mirror
- [`registry.json`](./registry.json) — Typed feed for web portals, CI, and scripts
- [`llms.txt`](./llms.txt) — Token-efficient index for AI coding agents
- [`benchmarks/LEDGER.md`](./benchmarks/LEDGER.md) — Longitudinal R&D decision log
- The catalog tables below

## Quick Start

```bash
# 1. Install polyglot workspaces
uv sync
pnpm install

# 2. Optional: configure provider keys for live API runs
cp .env.example .env

# 3. Verify everything (offline smoke tests + registry + lint + types)
pnpm check
pnpm test
```

## Common Workflows

```bash
# Scaffold a new recipe (golden-path | benchmark | devrel)
uv run python tools/registry_cli.py scaffold benchmark 002-context-compaction --runtime python

# Recompile registry.yaml, registry.json, llms.txt, README, and LEDGER
pnpm registry:build

# Validate schemas, graph edges (proven_by/builds_on/derived_from), metrics, and secrets
pnpm registry:validate

# Check canonical Golden Paths for staleness past verify_ttl_days
pnpm registry:stale

# Convert a .ipynb notebook into context-efficient markdown for AI review
uv run python tools/registry_cli.py strip-nb path/to/notebook.ipynb
```

## Recipe Catalog

<!-- REGISTRY:START -->

### Golden Paths (1)

| ID | Title | Runtime | Status | Proven By | Verified |
|---|---|---|---|---|---|
| [`gp-hybrid-tool-router`](./golden-paths/gp-hybrid-tool-router/README.md) | Production Hybrid Tool Router (TypeScript) | `typescript` | `canonical` | `rd-001-tool-search-scaling` | 2026-12-02 |

### Benchmarks & R&D Log (3)

| ID | Title | Runtime | Verdict | Key Finding | Verified |
|---|---|---|---|---|---|
| [`rd-001-tool-search-scaling`](./benchmarks/rd-001-tool-search-scaling/README.md) | Dynamic Hybrid Tool Search vs. Full Schema Injection (120 Tools) | `python` | `adopted` | Hybrid BM25 + trigram retrieval (k=10) reaches 100.0% recall across 48 multi-domain queries while cutting input tokens 88.8% and estimated turn cost 84.8% vs. full 120-tool injection, justifying promotion to gp-hybrid-tool-router. | 2026-12-02 |
| [`rd-002-skill-trigger-precision`](./benchmarks/rd-002-skill-trigger-precision/README.md) | Skill Trigger Precision & Recall Across Catalog Scale (15-80 Skills) | `python` | `nuanced` | At 80 skills (offline baseline), terse frontmatter drops to 65.0% pass (80.0% FPR); negative-bounded descriptions reach 100.0% recall (81.7% pass) but bloat prompt tokens to 4,086; combining negative boundaries + top-8 pre-routing hits 95.0% pass (20.0% FPR) while cutting tokens 84.9% to 617. Append live Gemini/Claude/OpenAI runs via --mode live-api. | 2026-12-02 |
| [`rd-003-mcp-tool-surface-granularity`](./benchmarks/rd-003-mcp-tool-surface-granularity/README.md) | Polymorphic app_rpc vs. Discrete MCP Tools vs. Hybrid Surface (24 Capabilities) | `typescript` | `nuanced` | Across 36 multi-turn MCP App/commerce sessions (offline baseline), pure polymorphic app_rpc cuts schema tokens 86.9% (287 vs 2,192) but adds 1.56 discovery turns, saving only 5.1% total cost; hybrid (6 core typed tools + inspect/app_rpc) cuts schema tokens 63.6%, cuts discovery turns 71.8% vs polymorphic, and wins total session cost (-22.9% vs discrete, -18.8% vs polymorphic). Append live provider runs via --mode live-api. | 2026-12-02 |

### DevRel Guides (1)

| ID | Title | Runtime | Difficulty | Time | Status |
|---|---|---|---|---|---|
| [`dr-mcp-eval-loop`](./devrel/dr-mcp-eval-loop/README.md) | Build an Automated Eval Loop for Your MCP Tool Catalog in 15 Minutes | `polyglot` | `intermediate` | 15m | `active` |

<!-- REGISTRY:END -->

## Conventions & Agent Usage

- See [AGENTS.md](./AGENTS.md) for instructions consumed by coding agents.
- See [STYLE_GUIDE.md](./STYLE_GUIDE.md) for track-specific authoring standards and the 20-point audit rubric.
- Portable agent skills live in [`skills/`](./skills/) (`cookbook-lookup`, `cookbook-audit`, `new-recipe`).
