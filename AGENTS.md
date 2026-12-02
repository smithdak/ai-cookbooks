# AGENTS.md — AI Cookbooks Operating Guide

This repository is a **registry-first, polyglot (TypeScript + Python), model-agnostic** cookbook covering three tracks: `golden-paths/`, `benchmarks/`, and `devrel/`.

## Fast Orientation (Read This First)

1. **Do not crawl folders manually.** Read [`llms.txt`](./llms.txt) (or [`registry.json`](./registry.json)) first to locate canonical Golden Paths, R&D benchmark verdicts, and DevRel guides.
2. **Never edit generated files directly.** `registry.yaml`, `registry.json`, `llms.txt`, `benchmarks/LEDGER.md`, and the catalog block in `README.md` are compiled from co-located `recipe.yaml` files via `pnpm registry:build`.
3. **Never read raw `.ipynb` JSON into context** if avoidable. Run `uv run python tools/registry_cli.py strip-nb <path> --include-text-outputs` and read the resulting markdown in `tmp/`.

## Essential Commands

```bash
# Recompile all registry outputs
pnpm registry:build

# Verify schemas, graph lineage, metrics envelopes, and secret hygiene
pnpm registry:validate

# Full local CI gate (registry sync + schema + ruff + biome + tsc)
pnpm check

# Run Python + TypeScript test suites
pnpm test

# Check canonical Golden Paths past verify_ttl_days
pnpm registry:stale

# Scaffold a new recipe
uv run python tools/registry_cli.py scaffold <golden-path|benchmark|devrel> <slug> --runtime <typescript|python|polyglot>
```

## Non-Negotiable Rules

1. **One source of truth per recipe:** Every folder under `golden-paths/`, `benchmarks/`, or `devrel/` MUST contain a valid `recipe.yaml`.
2. **Model ID discipline differs by track:**
   - **Golden Paths & DevRel:** Prefer current model aliases or provider-agnostic adapters so examples age gracefully.
   - **Benchmarks (`benchmarks/*/runs/*/metrics.json`):** ALWAYS record the exact model snapshot/version (`model_exact`) so historical runs stay scientifically reproducible. Never rewrite past run folders — append a new dated run under `runs/YYYY-MM-DD/`.
3. **Preserve compounding lineage:**
   - When a benchmark justifies a Golden Path, cite it in `proven_by`.
   - When a new Golden Path replaces an old one, mark the old one `status: deprecated` and cite it in `supersedes`.
   - When an experiment builds on a prior benchmark, cite it in `builds_on`.
4. **Never commit secrets.** Read API keys from `.env` via environment variables; `pnpm registry:validate` fails on hardcoded key patterns.
5. **Follow `STYLE_GUIDE.md`** and run the `cookbook-audit` skill before marking a recipe `canonical` or `active`.

## Portable Agent Skills

- `skills/cookbook-lookup/SKILL.md` — Querying the registry and reading notebooks cleanly.
- `skills/cookbook-audit/SKILL.md` — Track-aware 20-point quality audit.
- `skills/new-recipe/SKILL.md` — Guided scaffolding and promotion across tracks.
