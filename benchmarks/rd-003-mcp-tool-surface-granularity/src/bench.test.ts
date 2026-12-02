import { describe, expect, it } from "vitest";
import { evaluateSurfaceOffline, getSurfaceTools } from "./bench.ts";
import { CAPABILITIES_24, buildTaskScenarios, validateToolPayload } from "./catalog.ts";

describe("rd-003-mcp-tool-surface-granularity", () => {
  it("exposes expected tool counts across all three surfaces", () => {
    expect(getSurfaceTools("discrete-24")).toHaveLength(24);
    expect(getSurfaceTools("polymorphic-rpc")).toHaveLength(3);
    expect(getSurfaceTools("hybrid-6-core-rpc")).toHaveLength(8);
  });

  it("validates real JSON Schema constraints on payloads", () => {
    const addCap = CAPABILITIES_24.find((c) => c.name === "cart_add_item");
    expect(addCap).toBeDefined();
    if (!addCap) return;

    expect(validateToolPayload(addCap, { cartId: "c1", sku: "SKU-1", quantity: 2 }).valid).toBe(
      true,
    );
    expect(validateToolPayload(addCap, { cartId: "c1", sku: "SKU-1", quantity: "two" }).valid).toBe(
      false,
    );
    expect(validateToolPayload(addCap, { cartId: "c1" }).valid).toBe(false);
  });

  it("shows hybrid cuts schema tokens vs discrete and cuts discovery turns vs polymorphic", async () => {
    const scenarios = buildTaskScenarios();
    const discrete = await evaluateSurfaceOffline("discrete", "discrete-24", scenarios);
    const poly = await evaluateSurfaceOffline("poly", "polymorphic-rpc", scenarios);
    const hybrid = await evaluateSurfaceOffline("hybrid", "hybrid-6-core-rpc", scenarios);

    expect(Number(hybrid.metrics.per_turn_schema_tokens)).toBeLessThan(
      Number(discrete.metrics.per_turn_schema_tokens) * 0.45,
    );
    expect(Number(hybrid.metrics.avg_discovery_turns)).toBeLessThan(
      Number(poly.metrics.avg_discovery_turns) * 0.5,
    );
    expect(Number(hybrid.metrics.cost_per_task_usd)).toBeLessThan(
      Number(discrete.metrics.cost_per_task_usd),
    );
  });
});
