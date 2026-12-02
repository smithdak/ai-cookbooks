---
name: cookbook-audit
description: Audit a Golden Path, Benchmark, or DevRel recipe against STYLE_GUIDE.md and the 20-point rubric. Use before promoting any recipe to canonical, active, or concluded status.
---

# Cookbook Audit

## Workflow

1. **Read `STYLE_GUIDE.md`** to load the exact track templates and 20-point rubric.
2. **Run automated checks first:**
   ```bash
   pnpm registry:check
   pnpm check
   ```
   - If the recipe includes a `.ipynb` notebook, run:
     ```bash
     uv run python tools/registry_cli.py strip-nb <path/to/notebook.ipynb> --include-text-outputs
     ```
     and review the stripped markdown in `tmp/`.
3. **Inspect metadata & evidence:**
   - Verify `recipe.yaml` links (`proven_by`, `builds_on`, `derived_from`, `supersedes`).
   - For `benchmark`: confirm `runs/<latest>/metrics.json` records `model_exact` and matches the claims in `README.md` and `recipe.yaml`.
   - For `golden-path`: run `golden_path.verify_command` and confirm it passes cleanly.
   - For `devrel`: confirm quickstart commands run copy-paste cleanly from repo root.
4. **Score objectively (0–5 per dimension, total /20)** using the track table in `STYLE_GUIDE.md`.

## Audit Report Format

```markdown
### Executive Summary
- **Recipe:** `<id>` (`<track>`)
- **Overall Score:** X/20 (Pass threshold: 16/20)
- **Strengths:** ...
- **Critical Gaps:** ...

### Dimension Scores
1. **<Dim 1>:** X/5 — concrete file/line observations
2. **<Dim 2>:** X/5 — concrete file/line observations
3. **<Dim 3>:** X/5 — concrete file/line observations
4. **<Dim 4>:** X/5 — concrete file/line observations

### Recommended Fixes
- [ ] Actionable fix with exact file path
```
