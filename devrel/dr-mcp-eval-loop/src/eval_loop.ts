import { pathToFileURL } from "node:url";
import { type MetricsEnvelope, formatMetricsMarkdown, measureMs, percentile } from "@cookbook/kit";

export interface McpToolManifestItem {
  name: string;
  description: string;
  tags: string[];
  estimatedTokens: number;
}

export interface EvalCase {
  prompt: string;
  expectedTool: string;
}

export interface EvalReport {
  envelope: MetricsEnvelope;
  failures: Array<{ prompt: string; expectedTool: string; gotTopTools: string[] }>;
}

const TOKEN_RE = /[a-z0-9]+/g;

function scoreOverlap(prompt: string, tool: McpToolManifestItem): number {
  const qSet = new Set(prompt.toLowerCase().match(TOKEN_RE) ?? []);
  const docTokens =
    `${tool.name.replaceAll("_", " ")} ${tool.description} ${tool.tags.join(" ")}`
      .toLowerCase()
      .match(TOKEN_RE) ?? [];
  let matches = 0;
  for (const tok of docTokens) {
    if (qSet.has(tok)) matches += 1;
  }
  return matches / Math.max(Math.sqrt(docTokens.length), 1);
}

export const FIXTURE_MANIFEST: McpToolManifestItem[] = [
  {
    name: "refund_charge",
    description: "Issue a full or partial refund for a settled customer payment",
    tags: ["billing", "stripe", "reimburse"],
    estimatedTokens: 130,
  },
  {
    name: "rollback_deployment",
    description: "Revert a Kubernetes deployment to its previous healthy revision",
    tags: ["k8s", "deploy", "incident"],
    estimatedTokens: 140,
  },
  {
    name: "explain_query_plan",
    description: "Run EXPLAIN ANALYZE to diagnose slow Postgres SQL queries",
    tags: ["postgres", "sql", "latency"],
    estimatedTokens: 130,
  },
  {
    name: "scan_dependency_cves",
    description: "Audit lockfiles for known CVE security vulnerabilities",
    tags: ["security", "cve", "sbom"],
    estimatedTokens: 120,
  },
  {
    name: "find_free_slots",
    description: "Find overlapping open meeting windows across attendee calendars",
    tags: ["calendar", "scheduling", "availability"],
    estimatedTokens: 115,
  },
];

export const FIXTURE_CASES: EvalCase[] = [
  { prompt: "reimburse a settled customer payment on stripe", expectedTool: "refund_charge" },
  { prompt: "revert a broken kubernetes deployment revision", expectedTool: "rollback_deployment" },
  {
    prompt: "diagnose a slow postgres sql query with explain analyze",
    expectedTool: "explain_query_plan",
  },
  { prompt: "check lockfiles for known CVE vulnerabilities", expectedTool: "scan_dependency_cves" },
  {
    prompt: "find overlapping open meeting windows for attendees",
    expectedTool: "find_free_slots",
  },
];

export async function runMcpCatalogEval(
  manifest: readonly McpToolManifestItem[] = FIXTURE_MANIFEST,
  cases: readonly EvalCase[] = FIXTURE_CASES,
  topK = 2,
): Promise<EvalReport> {
  const latencies: number[] = [];
  const failures: EvalReport["failures"] = [];
  let passed = 0;

  for (const testCase of cases) {
    const { value: topTools, ms } = await measureMs(() =>
      [...manifest]
        .map((tool) => ({ tool, score: scoreOverlap(testCase.prompt, tool) }))
        .sort((a, b) => b.score - a.score)
        .slice(0, topK)
        .map((entry) => entry.tool),
    );
    latencies.push(ms);
    const names = topTools.map((t) => t.name);
    if (names.includes(testCase.expectedTool)) {
      passed += 1;
    } else {
      failures.push({
        prompt: testCase.prompt,
        expectedTool: testCase.expectedTool,
        gotTopTools: names,
      });
    }
  }

  const avgSchemaTokens = manifest
    .slice(0, topK)
    .reduce((sum, item) => sum + item.estimatedTokens, 0);

  const envelope: MetricsEnvelope = {
    schema_version: "1.0",
    benchmark_id: "dr-mcp-eval-loop",
    run_id: "2026-12-02",
    mode: "offline-fixture",
    dataset: { name: "mcp-catalog-smoke-v1", cases: cases.length },
    variants: [
      {
        name: `lexical-top-${topK}`,
        provider: "provider-agnostic",
        model_exact: "offline-overlap-v1",
        metrics: {
          pass_rate: Number((passed / Math.max(cases.length, 1)).toFixed(4)),
          p50_latency_ms: Number(percentile(latencies, 50).toFixed(3)),
          p95_latency_ms: Number(percentile(latencies, 95).toFixed(3)),
          avg_input_tokens: avgSchemaTokens,
          cost_per_task_usd: 0,
        },
      },
    ],
  };

  return { envelope, failures };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const report = await runMcpCatalogEval();
  console.log(formatMetricsMarkdown(report.envelope));
  if (report.failures.length > 0) {
    console.error("Eval failures:", report.failures);
    process.exitCode = 1;
  }
}
