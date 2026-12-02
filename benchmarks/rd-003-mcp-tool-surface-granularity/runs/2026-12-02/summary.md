# Run Summary: `rd-003-mcp-tool-surface-granularity` (2026-12-02)

- **Mode:** `offline-fixture`
- **Dataset:** `mcp-app-commerce-24-caps-36-sessions-v1` (36 cases)

| Variant | Provider | Model | Pass Rate | p50 Latency (ms) | Avg Input Tokens | Cost / Task (USD) |
|---|---|---|---:|---:|---:|---:|
| `discrete-24-tools` | `provider-agnostic` | `offline-schema-sim-v1+blended-1.25-per-1m` | 100.0% | 0.0 | 10796 | $0.01463 |
| `polymorphic-app-rpc-3-tools` | `provider-agnostic` | `offline-schema-sim-v1+blended-1.25-per-1m` | 100.0% | 0.0 | 9795 | $0.01389 |
| `hybrid-6-core-plus-rpc-8-tools` | `provider-agnostic` | `offline-schema-sim-v1+blended-1.25-per-1m` | 100.0% | 0.0 | 7996 | $0.01128 |

**Notes:** Compares 24 discrete typed MCP tools, 3-tool polymorphic app_rpc + inspect, and hybrid 6-core + app_rpc across 1-turn, 4-turn, and 10-turn sessions.
