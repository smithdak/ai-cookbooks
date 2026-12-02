import { estimateCostUsd, measureMs } from "@cookbook/kit";
import { HybridToolRouter, type ToolSpec } from "./router.ts";

const demoCatalog: ToolSpec[] = [
  {
    name: "search_knowledge_base",
    domain: "docs",
    description: "Search internal runbooks and RFCs",
    pinned: true,
    estimatedTokens: 110,
  },
  {
    name: "rollback_deployment",
    domain: "kubernetes",
    description: "Revert a Kubernetes deployment to its previous healthy revision",
    tags: ["k8s", "incident", "undo"],
    estimatedTokens: 135,
  },
  {
    name: "explain_query_plan",
    domain: "postgres",
    description: "Run EXPLAIN ANALYZE to diagnose slow SQL queries",
    tags: ["sql", "index", "planner"],
    estimatedTokens: 125,
  },
  {
    name: "refund_charge",
    domain: "billing",
    description: "Issue a full or partial refund for a settled customer payment",
    tags: ["stripe", "reimburse"],
    estimatedTokens: 130,
  },
];

// Pad catalog to 60 tools to illustrate real savings
for (let i = 0; i < 56; i += 1) {
  demoCatalog.push({
    name: `auxiliary_tool_${i + 1}`,
    domain: "ops",
    description: `Auxiliary operational tool number ${i + 1} for telemetry inspection`,
    estimatedTokens: 125,
  });
}

const router = new HybridToolRouter(demoCatalog);
const query = "revert broken k8s deployment to previous healthy revision";

const { value: result, ms } = await measureMs(() =>
  router.route(query, { topK: 6, maxSchemaTokens: 1_200 }),
);

const fullTokens = demoCatalog.reduce((sum, t) => sum + (t.estimatedTokens ?? 125), 0);
const savingsPct = ((1 - result.estimatedSchemaTokens / fullTokens) * 100).toFixed(1);
const routedCost = estimateCostUsd(result.estimatedSchemaTokens, 180, {
  inputPer1mUsd: 1.25,
  outputPer1mUsd: 5.0,
});

console.log(`Query: "${query}"`);
console.log(`Routed ${result.tools.length}/${demoCatalog.length} tools in ${ms.toFixed(2)}ms`);
console.log(
  `Schema tokens: ${result.estimatedSchemaTokens} vs ${fullTokens} (-${savingsPct}%) | Est. turn cost: $${routedCost}`,
);
console.log(`Selected: ${result.tools.map((t) => t.name).join(", ")}`);
