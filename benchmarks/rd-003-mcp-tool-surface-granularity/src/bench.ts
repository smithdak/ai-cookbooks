import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import {
  type MetricsEnvelope,
  type VariantResult,
  estimateCostUsd,
  measureMs,
  percentile,
  writeRunArtifacts,
} from "@cookbook/kit";
import {
  CAPABILITIES_24,
  type McpCapability,
  type McpToolDefinition,
  type TaskScenario,
  approxTokens,
  buildDiscrete24Surface,
  buildHybridSurface,
  buildPolymorphicRpcSurface,
  buildTaskScenarios,
  validateToolPayload,
} from "./catalog.ts";

const BENCHMARK_ID = "rd-003-mcp-tool-surface-granularity";
const HERE = dirname(fileURLToPath(import.meta.url));
const BENCHMARK_DIR = resolve(HERE, "..");

const PRICING = { inputPer1mUsd: 1.25, outputPer1mUsd: 5.0 };
const CACHED_INPUT_MULTIPLIER = 0.2; // 80% prompt-cache discount on repeated turns
const SYSTEM_PROMPT_TOKENS = 280;
const USER_STEP_TOKENS = 48;
const ASSISTANT_TOOL_CALL_TOKENS = 65;
const TOOL_RESULT_TOKENS = 95;

export type SurfaceKind = "discrete-24" | "polymorphic-rpc" | "hybrid-6-core-rpc";

export function getSurfaceTools(kind: SurfaceKind): McpToolDefinition[] {
  if (kind === "discrete-24") return buildDiscrete24Surface();
  if (kind === "polymorphic-rpc") return buildPolymorphicRpcSurface();
  return buildHybridSurface();
}

function buildInspectResponseForDomain(domain: McpCapability["domain"]): Record<string, unknown> {
  return {
    domain,
    actions: CAPABILITIES_24.filter((c) => c.domain === domain).map((c) => ({
      action: c.name,
      description: c.description,
      inputSchema: c.inputSchema,
    })),
  };
}

export async function evaluateSurfaceOffline(
  name: string,
  kind: SurfaceKind,
  scenarios: readonly TaskScenario[],
): Promise<VariantResult> {
  const tools = getSurfaceTools(kind);
  const directToolNames = new Set(tools.map((t) => t.name));
  const capByName = new Map(CAPABILITIES_24.map((c) => [c.name, c]));
  const schemaTokens = approxTokens(tools);

  const latencies: number[] = [];
  let totalTurns = 0;
  let totalDiscoveryTurns = 0;
  let totalSteps = 0;
  let validFirstTrySteps = 0;
  let totalUncachedInTokens = 0;
  let totalEffectiveCachedInTokens = 0;
  let totalOutTokens = 0;
  let passedSessions = 0;

  for (const scenario of scenarios) {
    const { value: sessionResult, ms } = await measureMs(() => {
      const inspectedDomains = new Set<McpCapability["domain"]>();
      let historyTokens = 0;
      let turns = 0;
      let discoveryTurns = 0;
      let uncachedIn = 0;
      let cachedIn = 0;
      let outTokens = 0;
      let allValid = true;

      for (const step of scenario.steps) {
        totalSteps += 1;
        const cap = capByName.get(step.capability);
        if (!cap) throw new Error(`Unknown capability ${step.capability}`);

        const needsRpc = !directToolNames.has(cap.name);
        if (needsRpc && !inspectedDomains.has(cap.domain)) {
          // Cold domain call on app_rpc requires 1 inspect_actions round-trip first
          const turnInput = SYSTEM_PROMPT_TOKENS + schemaTokens + historyTokens + USER_STEP_TOKENS;
          uncachedIn += turnInput;
          cachedIn +=
            turns === 0
              ? turnInput
              : (SYSTEM_PROMPT_TOKENS + schemaTokens) * CACHED_INPUT_MULTIPLIER +
                historyTokens +
                USER_STEP_TOKENS;
          outTokens += ASSISTANT_TOOL_CALL_TOKENS;
          turns += 1;
          discoveryTurns += 1;

          const inspectPayload = buildInspectResponseForDomain(cap.domain);
          historyTokens +=
            USER_STEP_TOKENS + ASSISTANT_TOOL_CALL_TOKENS + approxTokens(inspectPayload);
          inspectedDomains.add(cap.domain);
        }

        // Execute the target tool / app_rpc invocation and validate against real JSON Schema
        const validation = validateToolPayload(cap, step.validPayload);
        if (validation.valid) {
          validFirstTrySteps += 1;
        } else {
          allValid = false;
        }

        const turnInput = SYSTEM_PROMPT_TOKENS + schemaTokens + historyTokens + USER_STEP_TOKENS;
        uncachedIn += turnInput;
        cachedIn +=
          turns === 0
            ? turnInput
            : (SYSTEM_PROMPT_TOKENS + schemaTokens) * CACHED_INPUT_MULTIPLIER +
              historyTokens +
              USER_STEP_TOKENS;
        outTokens += ASSISTANT_TOOL_CALL_TOKENS;
        turns += 1;
        historyTokens += USER_STEP_TOKENS + ASSISTANT_TOOL_CALL_TOKENS + TOOL_RESULT_TOKENS;
      }

      return { turns, discoveryTurns, uncachedIn, cachedIn, outTokens, allValid };
    });

    latencies.push(ms);
    totalTurns += sessionResult.turns;
    totalDiscoveryTurns += sessionResult.discoveryTurns;
    totalUncachedInTokens += sessionResult.uncachedIn;
    totalEffectiveCachedInTokens += sessionResult.cachedIn;
    totalOutTokens += sessionResult.outTokens;
    if (sessionResult.allValid) passedSessions += 1;
  }

  const n = Math.max(scenarios.length, 1);
  const avgUncachedIn = Number((totalUncachedInTokens / n).toFixed(1));
  const avgCachedIn = Number((totalEffectiveCachedInTokens / n).toFixed(1));
  const avgOut = Number((totalOutTokens / n).toFixed(1));

  return {
    name,
    provider: "provider-agnostic",
    model_exact: "offline-schema-sim-v1+blended-1.25-per-1m",
    config: {
      surface: kind,
      exposed_tool_count: tools.length,
      per_turn_schema_tokens: schemaTokens,
    },
    metrics: {
      pass_rate: Number((passedSessions / n).toFixed(4)),
      first_try_payload_validity: Number((validFirstTrySteps / Math.max(totalSteps, 1)).toFixed(4)),
      exposed_tool_count: tools.length,
      per_turn_schema_tokens: schemaTokens,
      avg_turns_per_task: Number((totalTurns / n).toFixed(2)),
      avg_discovery_turns: Number((totalDiscoveryTurns / n).toFixed(2)),
      p50_latency_ms: Number(percentile(latencies, 50).toFixed(3)),
      p95_latency_ms: Number(percentile(latencies, 95).toFixed(3)),
      avg_input_tokens: avgUncachedIn,
      avg_effective_cached_input_tokens: avgCachedIn,
      avg_output_tokens: avgOut,
      cost_per_task_usd: estimateCostUsd(avgUncachedIn, avgOut, PRICING),
      cached_cost_per_task_usd: estimateCostUsd(avgCachedIn, avgOut, PRICING),
    },
  };
}

interface LiveToolCall {
  name: string;
  args: Record<string, unknown>;
}

async function callLiveSingleTurn(
  provider: "gemini" | "claude" | "openai",
  model: string,
  tools: McpToolDefinition[],
  prompt: string,
): Promise<{ calls: LiveToolCall[]; inputTokens: number; outputTokens: number }> {
  const systemInstruction =
    "You are an MCP tool-calling agent. Select the best available tool to fulfill the request. " +
    "If the needed action is not a top-level tool, call inspect_actions first or app_rpc if you know the schema.";

  if (provider === "openai") {
    const key = process.env.OPENAI_API_KEY;
    if (!key) throw new Error("OPENAI_API_KEY is not set.");
    const res = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
      body: JSON.stringify({
        model,
        temperature: 0,
        messages: [
          { role: "system", content: systemInstruction },
          { role: "user", content: prompt },
        ],
        tools: tools.map((t) => ({
          type: "function",
          function: { name: t.name, description: t.description, parameters: t.inputSchema },
        })),
        tool_choice: "required",
      }),
    });
    const data = (await res.json()) as {
      choices?: Array<{
        message?: { tool_calls?: Array<{ function: { name: string; arguments: string } }> };
      }>;
      usage?: { prompt_tokens?: number; completion_tokens?: number };
    };
    const calls = (data.choices?.[0]?.message?.tool_calls ?? []).map((tc) => ({
      name: tc.function.name,
      args: JSON.parse(tc.function.arguments || "{}") as Record<string, unknown>,
    }));
    return {
      calls,
      inputTokens: data.usage?.prompt_tokens ?? approxTokens(tools),
      outputTokens: data.usage?.completion_tokens ?? 60,
    };
  }

  if (provider === "claude") {
    const key = process.env.ANTHROPIC_API_KEY;
    if (!key) throw new Error("ANTHROPIC_API_KEY is not set.");
    const res = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
      },
      body: JSON.stringify({
        model,
        max_tokens: 256,
        temperature: 0,
        system: systemInstruction,
        messages: [{ role: "user", content: prompt }],
        tools: tools.map((t) => ({
          name: t.name,
          description: t.description,
          input_schema: t.inputSchema,
        })),
        tool_choice: { type: "any" },
      }),
    });
    const data = (await res.json()) as {
      content?: Array<{ type: string; name?: string; input?: Record<string, unknown> }>;
      usage?: { input_tokens?: number; output_tokens?: number };
    };
    const calls = (data.content ?? [])
      .filter((b) => b.type === "tool_use" && b.name)
      .map((b) => ({ name: b.name as string, args: b.input ?? {} }));
    return {
      calls,
      inputTokens: data.usage?.input_tokens ?? approxTokens(tools),
      outputTokens: data.usage?.output_tokens ?? 60,
    };
  }

  const key = process.env.GEMINI_API_KEY;
  if (!key) throw new Error("GEMINI_API_KEY is not set.");
  const res = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${key}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: systemInstruction }] },
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        tools: [
          {
            functionDeclarations: tools.map((t) => ({
              name: t.name,
              description: t.description,
              parameters: t.inputSchema,
            })),
          },
        ],
        toolConfig: { functionCallingConfig: { mode: "ANY" } },
      }),
    },
  );
  const data = (await res.json()) as {
    candidates?: Array<{
      content?: {
        parts?: Array<{ functionCall?: { name: string; args?: Record<string, unknown> } }>;
      };
    }>;
    usageMetadata?: { promptTokenCount?: number; candidatesTokenCount?: number };
  };
  const parts = data.candidates?.[0]?.content?.parts ?? [];
  const calls = parts
    .filter((p) => p.functionCall)
    .map((p) => ({ name: p.functionCall?.name ?? "", args: p.functionCall?.args ?? {} }));
  return {
    calls,
    inputTokens: data.usageMetadata?.promptTokenCount ?? approxTokens(tools),
    outputTokens: data.usageMetadata?.candidatesTokenCount ?? 60,
  };
}

async function evaluateSurfaceLive(
  name: string,
  kind: SurfaceKind,
  scenarios: readonly TaskScenario[],
  provider: "gemini" | "claude" | "openai",
  model: string,
): Promise<VariantResult> {
  const tools = getSurfaceTools(kind);
  const directNames = new Set(tools.map((t) => t.name));
  const capByName = new Map(CAPABILITIES_24.map((c) => [c.name, c]));
  const quickCases = scenarios.filter((s) => s.sessionKind === "quick-1-turn");

  let passed = 0;
  const latencies: number[] = [];
  const inTokens: number[] = [];
  const outTokens: number[] = [];

  for (const scenario of quickCases) {
    const step = scenario.steps[0];
    const cap = capByName.get(step.capability);
    if (!cap) continue;
    const { value, ms } = await measureMs(() =>
      callLiveSingleTurn(provider, model, tools, step.prompt),
    );
    latencies.push(ms);
    inTokens.push(value.inputTokens);
    outTokens.push(value.outputTokens);

    const call = value.calls[0];
    if (!call) continue;
    if (directNames.has(cap.name)) {
      if (call.name === cap.name && validateToolPayload(cap, call.args).valid) passed += 1;
    } else if (call.name === "inspect_actions") {
      passed += 1; // Correct discovery behavior on unseen long-tail action
    } else if (call.name === "app_rpc" && call.args.action === cap.name) {
      const payload = (call.args.payload ?? {}) as Record<string, unknown>;
      if (validateToolPayload(cap, payload).valid) passed += 1;
    }
  }

  const avgIn = Number(
    (inTokens.reduce((a, b) => a + b, 0) / Math.max(inTokens.length, 1)).toFixed(1),
  );
  const avgOut = Number(
    (outTokens.reduce((a, b) => a + b, 0) / Math.max(outTokens.length, 1)).toFixed(1),
  );

  return {
    name,
    provider,
    model_exact: model,
    config: {
      surface: kind,
      exposed_tool_count: tools.length,
      evaluated_quick_cases: quickCases.length,
    },
    metrics: {
      pass_rate: Number((passed / Math.max(quickCases.length, 1)).toFixed(4)),
      exposed_tool_count: tools.length,
      per_turn_schema_tokens: approxTokens(tools),
      p50_latency_ms: Number(percentile(latencies, 50).toFixed(1)),
      p95_latency_ms: Number(percentile(latencies, 95).toFixed(1)),
      avg_input_tokens: avgIn,
      avg_output_tokens: avgOut,
      cost_per_task_usd: estimateCostUsd(avgIn, avgOut, PRICING),
    },
  };
}

function parseCliArgs(argv: string[]): {
  runId: string;
  mode: "offline-fixture" | "live-api";
  provider: "gemini" | "claude" | "openai";
  model: string;
} {
  let runId = "2026-12-02";
  let mode: "offline-fixture" | "live-api" = "offline-fixture";
  let provider: "gemini" | "claude" | "openai" = "gemini";
  let model = "gemini-2.5-flash";

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--run-id" && argv[i + 1]) runId = argv[++i];
    else if (arg === "--mode" && argv[i + 1]) mode = argv[++i] as "offline-fixture" | "live-api";
    else if (arg === "--provider" && argv[i + 1])
      provider = argv[++i] as "gemini" | "claude" | "openai";
    else if (arg === "--model" && argv[i + 1]) model = argv[++i];
  }
  return { runId, mode, provider, model };
}

export async function runBenchmark(
  argv: string[] = process.argv.slice(2),
): Promise<MetricsEnvelope> {
  const opts = parseCliArgs(argv);
  const scenarios = buildTaskScenarios();

  const surfaceDefs: Array<{ name: string; kind: SurfaceKind }> = [
    { name: "discrete-24-tools", kind: "discrete-24" },
    { name: "polymorphic-app-rpc-3-tools", kind: "polymorphic-rpc" },
    { name: "hybrid-6-core-plus-rpc-8-tools", kind: "hybrid-6-core-rpc" },
  ];

  const variants: VariantResult[] = [];
  for (const def of surfaceDefs) {
    if (opts.mode === "live-api") {
      variants.push(
        await evaluateSurfaceLive(def.name, def.kind, scenarios, opts.provider, opts.model),
      );
    } else {
      variants.push(await evaluateSurfaceOffline(def.name, def.kind, scenarios));
    }
  }

  const hashHex = createHash("sha256").update(JSON.stringify(scenarios)).digest("hex").slice(0, 16);

  const envelope: MetricsEnvelope = {
    schema_version: "1.0",
    benchmark_id: BENCHMARK_ID,
    run_id: opts.runId,
    mode: opts.mode,
    dataset: {
      name: "mcp-app-commerce-24-caps-36-sessions-v1",
      cases: scenarios.length,
      hash: `sha256:${hashHex}`,
    },
    variants,
    notes:
      "Compares 24 discrete typed MCP tools, 3-tool polymorphic app_rpc + inspect, and hybrid 6-core + app_rpc across 1-turn, 4-turn, and 10-turn sessions.",
  };

  const runDir = resolve(BENCHMARK_DIR, "runs", opts.runId);
  const { metricsPath, summaryPath } = writeRunArtifacts(envelope, runDir);
  console.log(`Wrote ${metricsPath}`);
  console.log(`Wrote ${summaryPath}`);

  for (const v of variants) {
    const m = v.metrics;
    console.log(
      `  ${v.name.padEnd(32)} tools=${String(m.exposed_tool_count ?? "-").padStart(2)} ` +
        `schema_tok=${String(m.per_turn_schema_tokens ?? "-").padStart(4)} ` +
        `turns=${String(m.avg_turns_per_task ?? "-").padStart(4)} ` +
        `disc=${String(m.avg_discovery_turns ?? "-").padStart(4)} ` +
        `in_tok=${String(m.avg_input_tokens ?? "-").padStart(7)} ` +
        `cost=$${Number(m.cost_per_task_usd ?? 0).toFixed(5)}`,
    );
  }
  return envelope;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await runBenchmark();
}
