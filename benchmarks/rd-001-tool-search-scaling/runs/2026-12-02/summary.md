# Run Summary: `rd-001-tool-search-scaling` (2026-12-02)

- **Mode:** `offline-fixture`
- **Dataset:** `enterprise-120-tools-48-queries-v1` (48 cases)

| Variant | Provider | Model | Pass Rate | p50 Latency (ms) | Avg Input Tokens | Cost / Task (USD) |
|---|---|---|---:|---:|---:|---:|
| `full-schema-120-tools` | `provider-agnostic` | `offline-retriever-v1+blended-1.25-per-1m` | 100.0% | 0.0 | 15220 | $0.01992 |
| `bm25-top-10` | `provider-agnostic` | `offline-retriever-v1+blended-1.25-per-1m` | 100.0% | 0.1 | 1702 | $0.00303 |
| `hybrid-bm25-trigram-top-10` | `provider-agnostic` | `offline-retriever-v1+blended-1.25-per-1m` | 100.0% | 1.4 | 1707 | $0.00303 |

**Notes:** Evaluates retrieval recall and schema token cost across 120 tools / 12 domains. Prompt cost uses blended mid-tier pricing ($1.25/1M in, $5.00/1M out).
