import { describe, expect, it } from "vitest";
import { HybridToolRouter, type ToolSpec } from "./router.ts";

const SAMPLE_TOOLS: ToolSpec[] = [
  {
    name: "search_docs",
    domain: "docs",
    description: "Search internal runbooks and architecture docs",
    tags: ["wiki", "help"],
    pinned: true,
    estimatedTokens: 100,
  },
  {
    name: "refund_charge",
    domain: "billing",
    description: "Issue a full or partial refund for a settled customer payment",
    tags: ["stripe", "reimburse", "credit"],
    estimatedTokens: 130,
  },
  {
    name: "rollback_deployment",
    domain: "kubernetes",
    description: "Revert a Kubernetes deployment to its previous healthy revision",
    tags: ["k8s", "incident", "undo"],
    estimatedTokens: 140,
  },
  {
    name: "explain_query_plan",
    domain: "postgres",
    description: "Run EXPLAIN ANALYZE to diagnose slow SQL queries",
    tags: ["sql", "database", "latency"],
    estimatedTokens: 130,
  },
  {
    name: "heavy_legacy_schema",
    domain: "crm",
    description: "Legacy CRM object mutation with massive nested JSON schema",
    tags: ["crm", "legacy"],
    estimatedTokens: 1_500,
  },
];

describe("HybridToolRouter", () => {
  it("always keeps pinned tools and ranks relevant tools first", async () => {
    const router = new HybridToolRouter(SAMPLE_TOOLS);
    const result = await router.route("reimburse a settled customer payment on stripe", {
      topK: 2,
      maxSchemaTokens: 500,
    });

    expect(result.tools[0]?.name).toBe("search_docs");
    expect(result.tools[1]?.name).toBe("refund_charge");
    expect(result.estimatedSchemaTokens).toBeLessThanOrEqual(500);
  });

  it("enforces maxSchemaTokens budget and tracks dropped tools", async () => {
    const router = new HybridToolRouter(SAMPLE_TOOLS);
    const result = await router.route("legacy crm nested schema", {
      topK: 4,
      maxSchemaTokens: 350,
    });

    expect(result.tools.some((t) => t.name === "heavy_legacy_schema")).toBe(false);
    expect(result.droppedByBudget).toBeGreaterThanOrEqual(1);
    expect(result.estimatedSchemaTokens).toBeLessThanOrEqual(350);
  });

  it("blends optional async semantic scores when provided", async () => {
    const router = new HybridToolRouter(SAMPLE_TOOLS);
    const result = await router.route("undo bad production rollout", {
      topK: 2,
      semanticScorer: async () =>
        new Map([
          ["rollback_deployment", 0.98],
          ["refund_charge", 0.05],
        ]),
    });

    expect(result.tools.map((t) => t.name)).toContain("rollback_deployment");
  });
});
