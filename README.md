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

### Benchmarks & R&D Log (1)

| ID | Title | Runtime | Verdict | Key Finding | Verified |
|---|---|---|---|---|---|
| [`rd-001-tool-search-scaling`](./benchmarks/rd-001-tool-search-scaling/README.md) | Dynamic Hybrid Tool Search vs. Full Schema Injection (120 Tools) | `python` | `adopted` | Hybrid BM25 + trigram retrieval (k=10) reaches 100.0% recall across 48 multi-domain queries while cutting input tokens 88.8% and estimated turn cost 84.8% vs. full 120-tool injection, justifying promotion to gp-hybrid-tool-router. | 2026-12-02 |

### DevRel Guides (1)

| ID | Title | Runtime | Difficulty | Time | Status |
|---|---|---|---|---|---|
| [`dr-mcp-eval-loop`](./devrel/dr-mcp-eval-loop/README.md) | Build an Automated Eval Loop for Your MCP Tool Catalog in 15 Minutes | `polyglot` | `intermediate` | 15m | `active` |

<!-- REGISTRY:END -->

## Conventions & Agent Usage

- See [AGENTS.md](./AGENTS.md) for instructions consumed by coding agents.
- See [STYLE_GUIDE.md](./STYLE_GUIDE.md) for track-specific authoring standards and the 20-point audit rubric.
- Portable agent skills live in [`skills/`](./skills/) (`cookbook-lookup`, `cookbook-audit`, `new-recipe`).
