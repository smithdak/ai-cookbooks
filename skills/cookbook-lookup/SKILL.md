---
name: cookbook-lookup
description: Query the AI Cookbooks registry to locate canonical Golden Paths, measured R&D benchmark verdicts, and DevRel guides. Use whenever researching patterns in this repo or adapting proven architectures to a project.
---

# Cookbook Lookup

## Workflow

1. **Start with `llms.txt` (or `registry.json`):**
   - Read `llms.txt` first — it lists every recipe's ID, track, status, summary, Golden Path `use_when`/`avoid_when`, and Benchmark `verdict` + `key_finding` in a single compact file.
   - If you need structured filtering (by `categories`, `runtime`, `providers`, `tags`, or graph edges), query `registry.json`.
2. **Check status and lineage before recommending a pattern:**
   - Prefer Golden Paths with `status: canonical`. Never recommend `deprecated` or `superseded` recipes — follow the `supersedes` pointer to its replacement.
   - Follow `proven_by` links to inspect the underlying R&D benchmark (`benchmarks/*/runs/*/summary.md`) when justifying architectural tradeoffs.
3. **Read notebooks safely:**
   - Before reading any `.ipynb` file, strip its raw JSON metadata into clean markdown:
     ```bash
     uv run python tools/registry_cli.py strip-nb <path/to/notebook.ipynb> --include-text-outputs
     ```
   - Read the generated file under `tmp/` instead of raw notebook JSON.
4. **Verify freshness:**
   - Check `last_verified` on canonical Golden Paths. If stale, run `pnpm registry:stale` and flag the age to the user before copying API calls blindly.
