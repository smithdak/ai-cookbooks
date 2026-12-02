# Cookbook Style Guide & 20-Point Audit Rubric

Every recipe in this repository belongs to one of three tracks. Frame every recipe around the **problem solved and evidence measured**, not around SDK boilerplate.

---

## Universal Rules

1. **One core concept per recipe.** Split orthogonal concerns into separate recipes and link them via `builds_on`, `proven_by`, or `derived_from`.
2. **Runnable from repo root.** Every `verify_command` or `repro_command` must run cleanly with documented prerequisites (and support an offline smoke fixture wherever possible).
3. **Explain before and after code.** Introduce *what* a code block or benchmark step tests before showing it, and explain *what we learned* immediately after its output.
4. **Committed outputs for notebooks & benchmarks.** Keep outputs inside `.ipynb` files and commit `runs/YYYY-MM-DD/{metrics.json,summary.md}` so readers and agents see real results without burning tokens.

---

## Track Templates

### Track 1: Golden Paths (`golden-paths/<id>/`)
Required README sections:
1. **Problem** (1–2 sentences + link to `proven_by` benchmark if any)
2. **Use When / Avoid When** (explicit decision boundary — prevents cargo-culting)
3. **Architecture & Tradeoffs** (why this design beat simpler/heavier alternatives)
4. **Run & Verify** (exact copy-pasteable `verify_command`)

**Good `Use When / Avoid When`:**
> - **Use when:** You expose >30 tools across 3+ MCP servers.
> - **Avoid when:** You have <20 static tools — direct schema injection + prompt caching is simpler.

**Bad:**
> This router is great for all AI agent applications.

### Track 2: Benchmarks & R&D Log (`benchmarks/<id>/`)
Required README sections:
1. **Question & Hypothesis** (falsifiable, stated before running)
2. **Methodology** (dataset size/hash, variants compared, pricing/latency assumptions)
3. **Latest Results & Decision Rule** (links to `runs/<date>/summary.md` + concrete adoption threshold)
4. **Reproduce or Append a New Run** (exact `repro_command`)

### Track 3: DevRel Guides (`devrel/<id>/`)
Required README sections:
1. **Why This Matters** (1–2 sentence hook grounded in a real developer pain point)
2. **Learning Objectives** (1 Terminal Learning Objective + 2–4 Enabling Learning Objectives)
3. **Quickstart** (working run in <5 minutes)
4. **Walkthrough** (demonstration over documentation)
5. **Next Steps** (concrete adaptation paths for the reader's own stack)

---

## Track-Aware 20-Point Audit Rubric

Used by `skills/cookbook-audit/SKILL.md`. Target score: **>= 16/20** before promoting to `canonical` / `active` / `concluded`.

| Track | Dim 1 (0–5) | Dim 2 (0–5) | Dim 3 (0–5) | Dim 4 (0–5) |
|---|---|---|---|---|
| **Golden Path** | Verifiability & Smoke Tests | Decision Boundaries & Tradeoffs | Code Clarity & Safety | Freshness & Multi-Provider Hygiene |
| **Benchmark** | Scientific Rigor & Reproducibility | Metric & Envelope Completeness | Actionable Verdict & Decision Rule | Lineage & Cost Transparency |
| **DevRel** | Problem-First Narrative & TLO/ELO | Time-to-First-Success | Code & Output Polish | Transferability to Real Projects |
