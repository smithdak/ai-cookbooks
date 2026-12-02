---
name: new-recipe
description: Scaffold, populate, validate, and register a new Golden Path, Benchmark, or DevRel recipe in the AI Cookbooks repo. Use whenever adding a new recipe or promoting a benchmark into a Golden Path.
---

# New Recipe Workflow

## Steps

1. **Choose the right track:**
   - Testing a hypothesis or comparing models/techniques -> `benchmark` (`rd-NNN-<slug>`)
   - Standardizing a proven production pattern (Rule of Three or `verdict: adopted`) -> `golden-path` (`gp-<slug>`)
   - External quickstart, talk demo, or blog walkthrough -> `devrel` (`dr-<slug>`)
2. **Check `llms.txt` first** so you don't duplicate an existing recipe, and identify any `builds_on`, `proven_by`, `derived_from`, or `supersedes` IDs.
3. **Scaffold with the registry CLI:**
   ```bash
   uv run python tools/registry_cli.py scaffold <golden-path|benchmark|devrel> <slug> --runtime <typescript|python|polyglot>
   ```
4. **Implement and run:**
   - Fill out `recipe.yaml` completely (zero `TODO` placeholders left behind).
   - For `benchmark`: use `cookbook_kit.write_run_artifacts` (Python) or `writeRunArtifacts` (`@cookbook/kit`) to generate schema-valid `runs/YYYY-MM-DD/{metrics.json,summary.md}`.
   - For `golden-path`: ensure `golden_path.verify_command` runs deterministically without requiring paid API keys for smoke verification.
   - For `devrel`: include TLOs/ELOs and verified copy-pasteable quickstart commands.
5. **Recompile & validate the entire repo:**
   ```bash
   pnpm registry:build
   pnpm check
   pnpm test
   ```
6. **Audit before promotion:** Run the `cookbook-audit` skill if promoting from `draft` to `canonical`, `active`, or `concluded`.
