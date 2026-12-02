# Dynamic Hybrid Tool Search vs. Full Schema Injection (120 Tools)

## Question & Hypothesis

- **Question:** When an agent connects to 100+ tools (e.g., 4–6 MCP servers), does top-k dynamic tool retrieval preserve target tool recall while drastically cutting schema token cost?
- **Hypothesis:** Hybrid BM25 + character trigram retrieval (`k=10` + 2 pinned core tools) will reduce average schema input tokens by >85% with sub-millisecond retrieval latency and >=95% recall.

## Methodology

`bench.py` builds a deterministic 120-tool catalog across 12 enterprise domains (billing, GitHub, Slack, Postgres, Kubernetes, Jira, AWS, analytics, calendar, docs, security, CRM) — 10 tools per domain, ~125 schema tokens each — and evaluates **48 natural-language user queries** (including synonym/paraphrase phrasing) across three retrieval strategies:

1. **`full-schema-120-tools`** — Passes every tool definition on every turn (baseline).
2. **`bm25-top-10`** — Pure lexical BM25 ranking over tool names, tags, and descriptions.
3. **`hybrid-bm25-trigram-top-10`** — Reciprocal rank fusion of BM25 + character 3-gram cosine similarity (plus 2 pinned core tools), handling morphological and paraphrase mismatches without requiring external vector infrastructure.

Each run writes a schema-validated `metrics.json` and rendered `summary.md` under `runs/<run_id>/`.

## Latest Results & Decision Rule

See [`runs/2026-12-02/summary.md`](./runs/2026-12-02/summary.md) and [`runs/2026-12-02/metrics.json`](./runs/2026-12-02/metrics.json).

- **Verdict:** `adopted` — Promoted into [`gp-hybrid-tool-router`](../../golden-paths/gp-hybrid-tool-router/README.md).
- **Decision Rule:**
  - **< 20 tools:** Pass all schemas directly with prompt caching.
  - **30–500 tools:** Use hybrid BM25 + trigram/embedding top-k (`k=8..12`) with pinned core tools and a hard schema token budget.

## Reproduce or Append a New Run

```bash
# Reproduce the committed offline benchmark run
uv run python benchmarks/rd-001-tool-search-scaling/bench.py --run-id 2026-12-02

# Append a fresh dated run snapshot (e.g., after tweaking weights or adding live embeddings)
uv run python benchmarks/rd-001-tool-search-scaling/bench.py --run-id 2026-12-15
```
