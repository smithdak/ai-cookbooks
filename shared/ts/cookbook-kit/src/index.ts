import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { performance } from "node:perf_hooks";

export interface ModelPricing {
  inputPer1mUsd: number;
  outputPer1mUsd: number;
}

export interface VariantMetrics {
  pass_rate: number;
  p50_latency_ms?: number;
  p95_latency_ms?: number;
  ttft_p50_ms?: number;
  avg_input_tokens?: number;
  avg_output_tokens?: number;
  cost_per_task_usd?: number;
  [key: string]: number | string | boolean | undefined;
}

export interface VariantResult {
  name: string;
  provider: string;
  model_exact: string;
  config?: Record<string, unknown>;
  metrics: VariantMetrics;
}

export interface MetricsEnvelope {
  schema_version: "1.0";
  benchmark_id: string;
  run_id: string;
  git_sha?: string;
  mode: "offline-fixture" | "live-api" | "hybrid";
  dataset: {
    name: string;
    cases: number;
    hash?: string;
  };
  variants: VariantResult[];
  notes?: string;
}

export function percentile(values: number[], p: number): number {
  if (values.length === 0) return 0;
  const ordered = [...values].sort((a, b) => a - b);
  if (ordered.length === 1) return ordered[0];
  const rank = (p / 100) * (ordered.length - 1);
  const low = Math.floor(rank);
  const high = Math.min(low + 1, ordered.length - 1);
  const weight = rank - low;
  return ordered[low] * (1 - weight) + ordered[high] * weight;
}

export function estimateCostUsd(
  inputTokens: number,
  outputTokens: number,
  pricing: ModelPricing,
): number {
  const total =
    (inputTokens / 1_000_000) * pricing.inputPer1mUsd +
    (outputTokens / 1_000_000) * pricing.outputPer1mUsd;
  return Number(total.toFixed(6));
}

export async function measureMs<T>(fn: () => Promise<T> | T): Promise<{ value: T; ms: number }> {
  const start = performance.now();
  const value = await fn();
  return { value, ms: performance.now() - start };
}

export function formatMetricsMarkdown(envelope: MetricsEnvelope): string {
  const lines = [
    `# Run Summary: \`${envelope.benchmark_id}\` (${envelope.run_id})`,
    "",
    `- **Mode:** \`${envelope.mode}\``,
    `- **Dataset:** \`${envelope.dataset.name}\` (${envelope.dataset.cases} cases)`,
    "",
    "| Variant | Provider | Model | Pass Rate | p50 Latency (ms) | Avg Input Tokens | Cost / Task (USD) |",
    "|---|---|---|---:|---:|---:|---:|",
  ];

  for (const variant of envelope.variants) {
    const m = variant.metrics;
    const passRate = `${(m.pass_rate * 100).toFixed(1)}%`;
    const p50 = (m.p50_latency_ms ?? 0).toFixed(1);
    const inTok = Math.round(m.avg_input_tokens ?? 0).toString();
    const cost = `$${(m.cost_per_task_usd ?? 0).toFixed(5)}`;
    lines.push(
      `| \`${variant.name}\` | \`${variant.provider}\` | \`${variant.model_exact}\` | ${passRate} | ${p50} | ${inTok} | ${cost} |`,
    );
  }

  if (envelope.notes) {
    lines.push("", `**Notes:** ${envelope.notes}`);
  }
  lines.push("");
  return lines.join("\n");
}

export function writeRunArtifacts(
  envelope: MetricsEnvelope,
  runDir: string,
): { metricsPath: string; summaryPath: string } {
  mkdirSync(runDir, { recursive: true });
  const metricsPath = join(runDir, "metrics.json");
  const summaryPath = join(runDir, "summary.md");
  writeFileSync(metricsPath, `${JSON.stringify(envelope, null, 2)}\n`, "utf-8");
  writeFileSync(summaryPath, formatMetricsMarkdown(envelope), "utf-8");
  return { metricsPath, summaryPath };
}
