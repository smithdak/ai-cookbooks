# Skill Trigger Precision & Recall Across Catalog Scale (15–80 Skills)

> **Lineage:** Builds on [`rd-001-tool-search-scaling`](../rd-001-tool-search-scaling/README.md) by applying top-k pre-routing to progressive-disclosure `SKILL.md` catalogs.

## Question & Hypothesis

- **Question:** As an agent workspace accumulates 15, 40, or 80 installed `SKILL.md` files (spanning overlapping domains like Sitecore XM Cloud vs. XP, Optimizely SaaS vs. PaaS, MCP servers vs. MCP Apps, firewall rules vs. route guards), when do skills start mis-triggering or activating unnecessarily — and how much do **negative boundaries** and **pre-routing** help?
- **Hypothesis:**
  1. Replacing terse 1-line frontmatter descriptions with explicit trigger phrases + negative boundaries (`Do NOT use for ...`) reduces cross-skill mis-triggers and false activations by >40%.
  2. Pre-routing 80 skills down to top-8 candidate frontmatters cuts frontmatter input tokens by >85% without sacrificing recall.

## Methodology

`bench.py` evaluates **60 prompts** (45 positive triggers targeting confusable domain neighbors + 15 negative controls where **no skill** should load) across an **80-skill enterprise DX / DXP / agent-infra catalog**:

1. **`terse-{15,40,80}-skills`** — Short 1-line descriptions typical of rushed skill authoring.
2. **`bounded-{15,40,80}-skills`** — Same catalog rewritten with explicit trigger conditions and negative boundaries (`Do NOT use for ...`).
3. **`bounded-80-skills-prerouted-top8`** — Narrows 80 bounded skills down to the top-8 candidates before trigger selection, applying the hybrid routing pattern from `rd-001-tool-search-scaling`.

### Dual Execution Modes
- **`--mode offline-fixture` (default):** Deterministic lexical + anti-trigger baseline scorer that runs in milliseconds with zero API keys, establishing an exact floor and validating frontmatter token economics.
- **`--mode live-api`:** Sends the exact same catalog frontmatter and 60 prompts directly to **Gemini**, **Claude**, or **OpenAI** (via `.env` keys) and writes dated live-model snapshots under `runs/YYYY-MM-DD-<provider>/`.

## Latest Results & Decision Rule

See [`runs/2026-12-02/summary.md`](./runs/2026-12-02/summary.md) and [`runs/2026-12-02/metrics.json`](./runs/2026-12-02/metrics.json).

- **Decision Rule (Offline Baseline):**
  - Always include **explicit negative boundaries** (`Do NOT use for X; use Y instead`) whenever two skills share a product or domain noun.
  - Above ~30 installed skills, pre-filter candidate frontmatters before injecting descriptions into the main agent system prompt.
  - Append live runs across your target frontier models (`--mode live-api`) before promoting to a canonical Golden Path.

## Reproduce or Append a Live Provider Run

```bash
# 1. Reproduce deterministic offline baseline
uv run python benchmarks/rd-002-skill-trigger-precision/bench.py --run-id 2026-12-02

# 2. Append live multi-provider runs (requires matching key in .env)
uv run python benchmarks/rd-002-skill-trigger-precision/bench.py --mode live-api --provider gemini --model gemini-2.5-flash --run-id 2026-12-02-gemini
uv run python benchmarks/rd-002-skill-trigger-precision/bench.py --mode live-api --provider claude --model claude-sonnet-4-5-20250929 --run-id 2026-12-02-claude
uv run python benchmarks/rd-002-skill-trigger-precision/bench.py --mode live-api --provider openai --model gpt-4.1-mini --run-id 2026-12-02-openai
```
