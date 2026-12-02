import { describe, expect, it } from "vitest";
import { runMcpCatalogEval } from "./eval_loop.ts";

describe("dr-mcp-eval-loop", () => {
  it("clears the 100% fixture recall gate under budget", async () => {
    const report = await runMcpCatalogEval();
    const primary = report.envelope.variants[0];
    expect(report.failures).toEqual([]);
    expect(primary?.metrics.pass_rate).toBe(1);
    expect(primary?.metrics.avg_input_tokens).toBeLessThanOrEqual(400);
  });
});
