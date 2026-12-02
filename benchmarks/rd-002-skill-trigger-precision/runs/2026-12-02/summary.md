# Run Summary: `rd-002-skill-trigger-precision` (2026-12-02)

- **Mode:** `offline-fixture`
- **Dataset:** `enterprise-dxp-mcp-80-skills-60-prompts-v1` (60 cases)

| Variant | Provider | Model | Pass Rate | p50 Latency (ms) | Avg Input Tokens | Cost / Task (USD) |
|---|---|---|---:|---:|---:|---:|
| `terse-15-skills` | `provider-agnostic` | `offline-bm25-boundary-v1` | 89.1% | 0.0 | 488 | $0.00084 |
| `bounded-15-skills` | `provider-agnostic` | `offline-bm25-boundary-v1` | 95.7% | 0.0 | 1204 | $0.00173 |
| `terse-40-skills` | `provider-agnostic` | `offline-bm25-boundary-v1` | 85.0% | 0.0 | 991 | $0.00146 |
| `bounded-40-skills` | `provider-agnostic` | `offline-bm25-boundary-v1` | 85.0% | 0.1 | 2427 | $0.00326 |
| `terse-80-skills` | `provider-agnostic` | `offline-bm25-boundary-v1` | 65.0% | 0.1 | 1840 | $0.00252 |
| `bounded-80-skills` | `provider-agnostic` | `offline-bm25-boundary-v1` | 81.7% | 0.2 | 4086 | $0.00533 |
| `bounded-80-prerouted-top8` | `provider-agnostic` | `offline-bm25-boundary-v1` | 95.0% | 0.3 | 617 | $0.00100 |

**Notes:** Compares terse vs. negative-bounded SKILL.md frontmatter across 15, 40, and 80 skills, plus top-8 hybrid pre-routing (building on rd-001-tool-search-scaling).
