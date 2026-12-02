import { describe, expect, it } from "vitest";
import { estimateCostUsd, formatMetricsMarkdown, measureMs, percentile } from "./index.ts";

describe("@cookbook/kit", () => {
  it("computes percentiles and cost accurately", () => {
    expect(percentile([10, 20, 30, 40, 50], 50)).toBe(30);
    expect(percentile([10, 20, 30, 40, 50], 95)).toBe(48);
    expect(estimateCostUsd(100_000, 10_000, { inputPer1mUsd: 0.5, outputPer1mUsd: 2.0 })).toBe(
      0.07,
    );
  });

  it("measures elapsed time and formats summary markdown", async () => {
    const { value, ms } = await measureMs(() => 42);
    expect(value).toBe(42);
    expect(ms).toBeGreaterThanOrEqual(0);

    const md = formatMetricsMarkdown({
      schema_version: "1.0",
      benchmark_id: "rd-000-ts-smoke",
      run_id: "2026-12-02",
      mode: "offline-fixture",
      dataset: { name: "smoke", cases: 1 },
      variants: [
        {
          name: "baseline",
          provider: "provider-agnostic",
          model_exact: "fixture-v1",
          metrics: { pass_rate: 1, p50_latency_ms: 5, avg_input_tokens: 120, cost_per_task_usd: 0 },
        },
      ],
    });
    expect(md).toContain("100.0%");
  });
});
