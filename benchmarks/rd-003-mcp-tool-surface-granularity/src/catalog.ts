export interface JsonSchemaProperty {
  type: "string" | "number" | "boolean" | "object" | "array";
  description: string;
  enum?: string[];
}

export interface JsonSchemaObject {
  type: "object";
  properties: Record<string, JsonSchemaProperty>;
  required: string[];
  additionalProperties?: boolean;
}

export interface McpCapability {
  name: string;
  domain: "ui" | "state" | "commerce" | "diagnostics";
  core: boolean; // true for the 6 highest-frequency capabilities (~75% of traffic)
  description: string;
  inputSchema: JsonSchemaObject;
}

export interface McpToolDefinition {
  name: string;
  description: string;
  inputSchema: JsonSchemaObject;
}

export interface TaskStep {
  prompt: string;
  capability: string;
  validPayload: Record<string, unknown>;
}

export interface TaskScenario {
  id: string;
  sessionKind: "quick-1-turn" | "workflow-4-turn" | "deep-10-turn";
  steps: TaskStep[];
}

export const CAPABILITIES_24: McpCapability[] = [
  // --- 6 CORE (Hot Path: ~75% of calls) ---
  {
    name: "open_app",
    domain: "ui",
    core: true,
    description: "Open or focus the interactive MCP App panel in the host side pane or full view.",
    inputSchema: {
      type: "object",
      properties: {
        view: {
          type: "string",
          description: "Target app route or panel tab",
          enum: ["dashboard", "inspector", "commerce", "logs"],
        },
        focus: { type: "boolean", description: "Bring the panel to foreground focus" },
      },
      required: ["view"],
    },
  },
  {
    name: "state_get",
    domain: "state",
    core: true,
    description: "Read a persisted key or namespace slice from the plugin state store.",
    inputSchema: {
      type: "object",
      properties: {
        namespace: { type: "string", description: "State namespace (e.g., ui, cart, session)" },
        key: { type: "string", description: "Optional specific key inside namespace" },
      },
      required: ["namespace"],
    },
  },
  {
    name: "state_update",
    domain: "state",
    core: true,
    description:
      "Atomically merge a JSON patch into persistent plugin state and broadcast to UI subscribers.",
    inputSchema: {
      type: "object",
      properties: {
        namespace: { type: "string", description: "State namespace to mutate" },
        patch: { type: "object", description: "Partial JSON object to merge" },
        reason: { type: "string", description: "Audit log label for the mutation" },
      },
      required: ["namespace", "patch"],
    },
  },
  {
    name: "widget_render",
    domain: "ui",
    core: true,
    description: "Mount or update a registered dashboard widget with typed props.",
    inputSchema: {
      type: "object",
      properties: {
        widgetId: { type: "string", description: "Registered widget identifier" },
        slot: {
          type: "string",
          description: "Layout grid slot",
          enum: ["main", "sidebar", "header", "drawer"],
        },
        props: { type: "object", description: "Serializable React widget props" },
      },
      required: ["widgetId", "slot"],
    },
  },
  {
    name: "cart_add_item",
    domain: "commerce",
    core: true,
    description: "Add a product SKU and quantity to an active UCP/ACP agentic shopping cart.",
    inputSchema: {
      type: "object",
      properties: {
        cartId: { type: "string", description: "Active shopping cart ID" },
        sku: { type: "string", description: "Catalog SKU identifier" },
        quantity: { type: "number", description: "Positive integer item quantity" },
      },
      required: ["cartId", "sku", "quantity"],
    },
  },
  {
    name: "cart_checkout_preview",
    domain: "commerce",
    core: true,
    description:
      "Compute itemized subtotal, tax, shipping, and policy checks before checkout confirmation.",
    inputSchema: {
      type: "object",
      properties: {
        cartId: { type: "string", description: "Active shopping cart ID" },
        currency: {
          type: "string",
          description: "ISO 4217 currency code",
          enum: ["USD", "EUR", "GBP", "CAD"],
        },
        includeDiscounts: { type: "boolean", description: "Apply eligible automatic discounts" },
      },
      required: ["cartId", "currency"],
    },
  },

  // --- 18 LONG-TAIL CAPABILITIES (~25% of calls) ---
  {
    name: "hmr_inspect_status",
    domain: "diagnostics",
    core: false,
    description:
      "Inspect Cordis plugin hot-reload count, mounted fibers, registered RPC actions, and errors.",
    inputSchema: {
      type: "object",
      properties: {
        includeFibers: { type: "boolean", description: "Include detailed Cordis fiber tree" },
      },
      required: [],
    },
  },
  {
    name: "hmr_reload_plugin",
    domain: "diagnostics",
    core: false,
    description: "Trigger an in-process hot reload of a single modular Cordis backend plugin.",
    inputSchema: {
      type: "object",
      properties: {
        pluginName: { type: "string", description: "Plugin module name under src/plugins/" },
        clearErrors: {
          type: "boolean",
          description: "Reset recorded HMR error buffer before reload",
        },
      },
      required: ["pluginName"],
    },
  },
  {
    name: "kv_list_keys",
    domain: "state",
    core: false,
    description: "List all keys stored in persistent KV storage matching an optional prefix.",
    inputSchema: {
      type: "object",
      properties: {
        prefix: { type: "string", description: "Optional key prefix filter" },
        limit: { type: "number", description: "Maximum number of keys to return" },
      },
      required: [],
    },
  },
  {
    name: "kv_delete_key",
    domain: "state",
    core: false,
    description: "Delete a specific key from persistent KV storage.",
    inputSchema: {
      type: "object",
      properties: {
        key: { type: "string", description: "Exact key to remove" },
      },
      required: ["key"],
    },
  },
  {
    name: "widget_resize",
    domain: "ui",
    core: false,
    description: "Adjust column span and height constraints for a mounted dashboard widget.",
    inputSchema: {
      type: "object",
      properties: {
        widgetId: { type: "string", description: "Mounted widget ID" },
        colSpan: { type: "number", description: "Grid columns (1-12)" },
        minHeightPx: { type: "number", description: "Minimum pixel height" },
      },
      required: ["widgetId", "colSpan"],
    },
  },
  {
    name: "widget_capture_snapshot",
    domain: "ui",
    core: false,
    description:
      "Capture a serialized DOM/state snapshot of a rendered widget for visual regression checks.",
    inputSchema: {
      type: "object",
      properties: {
        widgetId: { type: "string", description: "Widget ID to capture" },
        includeStyles: { type: "boolean", description: "Include computed CSS variables" },
      },
      required: ["widgetId"],
    },
  },
  {
    name: "cart_apply_coupon",
    domain: "commerce",
    core: false,
    description: "Validate and attach a promotional coupon code to an active shopping cart.",
    inputSchema: {
      type: "object",
      properties: {
        cartId: { type: "string", description: "Active cart ID" },
        code: { type: "string", description: "Promotional coupon code" },
      },
      required: ["cartId", "code"],
    },
  },
  {
    name: "cart_remove_item",
    domain: "commerce",
    core: false,
    description: "Remove a SKU or decrement item quantity in an active shopping cart.",
    inputSchema: {
      type: "object",
      properties: {
        cartId: { type: "string", description: "Active cart ID" },
        sku: { type: "string", description: "SKU to remove" },
      },
      required: ["cartId", "sku"],
    },
  },
  {
    name: "cart_estimate_shipping",
    domain: "commerce",
    core: false,
    description:
      "Estimate shipping carriers, transit times, and rates for a destination postal code.",
    inputSchema: {
      type: "object",
      properties: {
        cartId: { type: "string", description: "Active cart ID" },
        countryCode: { type: "string", description: "ISO 3166-1 alpha-2 country code" },
        postalCode: { type: "string", description: "Destination ZIP or postal code" },
      },
      required: ["cartId", "countryCode", "postalCode"],
    },
  },
  {
    name: "catalog_search_skus",
    domain: "commerce",
    core: false,
    description: "Search merchant product catalog by keyword, category, and price ceiling.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Search keyword phrase" },
        category: { type: "string", description: "Optional product category slug" },
        maxPriceUsd: { type: "number", description: "Maximum price filter in USD" },
      },
      required: ["query"],
    },
  },
  {
    name: "catalog_check_inventory",
    domain: "commerce",
    core: false,
    description: "Check real-time warehouse stock levels and fulfillment eligibility for a SKU.",
    inputSchema: {
      type: "object",
      properties: {
        sku: { type: "string", description: "Product SKU" },
        region: {
          type: "string",
          description: "Fulfillment region",
          enum: ["us-east", "us-west", "eu-central"],
        },
      },
      required: ["sku"],
    },
  },
  {
    name: "ucp_negotiate_terms",
    domain: "commerce",
    core: false,
    description: "Negotiate merchant capabilities, return window, and fulfillment SLA under UCP.",
    inputSchema: {
      type: "object",
      properties: {
        merchantId: { type: "string", description: "Merchant UCP identifier" },
        requestedPolicies: { type: "array", description: "List of required UCP policy URIs" },
      },
      required: ["merchantId", "requestedPolicies"],
    },
  },
  {
    name: "ucp_create_mandate",
    domain: "commerce",
    core: false,
    description:
      "Create a cryptographically signed spend-capped checkout mandate for delegated agent purchase.",
    inputSchema: {
      type: "object",
      properties: {
        cartId: { type: "string", description: "Cart ID bound to mandate" },
        maxTotalUsd: { type: "number", description: "Hard spend ceiling in USD" },
        expiresInMinutes: { type: "number", description: "Mandate TTL in minutes" },
      },
      required: ["cartId", "maxTotalUsd"],
    },
  },
  {
    name: "acp_verify_webhook",
    domain: "commerce",
    core: false,
    description: "Verify HMAC signature and replay timestamp on an incoming ACP commerce webhook.",
    inputSchema: {
      type: "object",
      properties: {
        signatureHeader: { type: "string", description: "Raw webhook signature header" },
        payloadHash: { type: "string", description: "SHA-256 hex digest of raw body" },
      },
      required: ["signatureHeader", "payloadHash"],
    },
  },
  {
    name: "audit_emit_event",
    domain: "diagnostics",
    core: false,
    description: "Append a structured compliance event to the session audit log.",
    inputSchema: {
      type: "object",
      properties: {
        eventType: { type: "string", description: "Event taxonomy identifier" },
        severity: { type: "string", description: "Log severity", enum: ["info", "warn", "error"] },
        metadata: { type: "object", description: "Structured key-value context" },
      },
      required: ["eventType", "severity"],
    },
  },
  {
    name: "diagnostics_dump_fibers",
    domain: "diagnostics",
    core: false,
    description: "Dump active Cordis service fibers and parent-child disposal relationships.",
    inputSchema: {
      type: "object",
      properties: {
        onlyLeaked: { type: "boolean", description: "Filter to suspected orphaned fibers only" },
      },
      required: [],
    },
  },
  {
    name: "diagnostics_list_effects",
    domain: "diagnostics",
    core: false,
    description: "List registered ctx.effect timers, watchers, and listeners per plugin.",
    inputSchema: {
      type: "object",
      properties: {
        pluginName: { type: "string", description: "Optional plugin filter" },
      },
      required: [],
    },
  },
  {
    name: "diagnostics_export_trace",
    domain: "diagnostics",
    core: false,
    description:
      "Export recent MCP JSON-RPC spans in OTLP JSON format for OpenTelemetry debugging.",
    inputSchema: {
      type: "object",
      properties: {
        lastMinutes: { type: "number", description: "Lookback window in minutes" },
        includePayloads: { type: "boolean", description: "Include sanitized request payloads" },
      },
      required: ["lastMinutes"],
    },
  },
];

export function buildDiscrete24Surface(): McpToolDefinition[] {
  return CAPABILITIES_24.map((cap) => ({
    name: cap.name,
    description: cap.description,
    inputSchema: cap.inputSchema,
  }));
}

export function buildPolymorphicRpcSurface(): McpToolDefinition[] {
  const openApp = CAPABILITIES_24.find((c) => c.name === "open_app");
  if (!openApp) throw new Error("open_app capability missing");
  return [
    {
      name: openApp.name,
      description: openApp.description,
      inputSchema: openApp.inputSchema,
    },
    {
      name: "inspect_actions",
      description:
        "Discover available app_rpc actions and their JSON Schema input requirements by domain (ui, state, commerce, diagnostics).",
      inputSchema: {
        type: "object",
        properties: {
          domain: {
            type: "string",
            description: "Optional domain filter",
            enum: ["ui", "state", "commerce", "diagnostics"],
          },
        },
        required: [],
      },
    },
    {
      name: "app_rpc",
      description:
        "Invoke any registered MCP App or commerce capability by action name and JSON payload. Call inspect_actions first if payload schema is unknown.",
      inputSchema: {
        type: "object",
        properties: {
          action: { type: "string", description: "Registered capability action name" },
          payload: { type: "object", description: "JSON arguments matching the action's schema" },
        },
        required: ["action", "payload"],
      },
    },
  ];
}

export function buildHybridSurface(): McpToolDefinition[] {
  const coreTools = CAPABILITIES_24.filter((c) => c.core).map((cap) => ({
    name: cap.name,
    description: cap.description,
    inputSchema: cap.inputSchema,
  }));
  return [
    ...coreTools,
    {
      name: "inspect_actions",
      description:
        "Discover long-tail app_rpc actions (diagnostics, HMR, KV admin, UCP/ACP policy ops) and their payload schemas.",
      inputSchema: {
        type: "object",
        properties: {
          domain: {
            type: "string",
            description: "Optional domain filter",
            enum: ["ui", "state", "commerce", "diagnostics"],
          },
        },
        required: [],
      },
    },
    {
      name: "app_rpc",
      description:
        "Invoke long-tail or hot-reloaded actions not exposed as top-level core tools. Call inspect_actions first if schema is unknown.",
      inputSchema: {
        type: "object",
        properties: {
          action: { type: "string", description: "Long-tail action name" },
          payload: { type: "object", description: "JSON payload matching action schema" },
        },
        required: ["action", "payload"],
      },
    },
  ];
}

export function approxTokens(value: unknown): number {
  const text = typeof value === "string" ? value : JSON.stringify(value);
  return Math.max(1, Math.ceil(text.length / 4));
}

export function validateToolPayload(
  capability: McpCapability,
  payload: Record<string, unknown>,
): { valid: boolean; errors: string[] } {
  const errors: string[] = [];
  const schema = capability.inputSchema;

  for (const req of schema.required) {
    if (!(req in payload) || payload[req] === undefined) {
      errors.push(`Missing required field '${req}'`);
    }
  }

  for (const [key, val] of Object.entries(payload)) {
    const prop = schema.properties[key];
    if (!prop) {
      errors.push(`Unknown field '${key}'`);
      continue;
    }
    if (prop.type === "array") {
      if (!Array.isArray(val)) errors.push(`Field '${key}' must be array`);
    } else if (prop.type === "object") {
      if (typeof val !== "object" || val === null || Array.isArray(val)) {
        errors.push(`Field '${key}' must be object`);
      }
    } else {
      const actualType: string = typeof val;
      if (actualType !== prop.type) {
        errors.push(`Field '${key}' must be ${prop.type}`);
      }
    }
    if (prop.enum && typeof val === "string" && !prop.enum.includes(val)) {
      errors.push(`Field '${key}' value '${val}' not in enum [${prop.enum.join(", ")}]`);
    }
  }

  return { valid: errors.length === 0, errors };
}

const STEP_BANK: Record<string, TaskStep> = {
  open_dashboard: {
    prompt: "Open the dashboard panel in focus mode",
    capability: "open_app",
    validPayload: { view: "dashboard", focus: true },
  },
  read_ui_state: {
    prompt: "Read the current ui state slice",
    capability: "state_get",
    validPayload: { namespace: "ui" },
  },
  update_theme: {
    prompt: "Update the ui state theme to dark with audit reason user-toggle",
    capability: "state_update",
    validPayload: { namespace: "ui", patch: { theme: "dark" }, reason: "user-toggle" },
  },
  render_chart: {
    prompt: "Mount the latency-pareto widget in the main slot",
    capability: "widget_render",
    validPayload: { widgetId: "latency-pareto", slot: "main", props: { range: "7d" } },
  },
  add_item: {
    prompt: "Add 2 units of SKU-KEYBOARD-01 to cart cart_101",
    capability: "cart_add_item",
    validPayload: { cartId: "cart_101", sku: "SKU-KEYBOARD-01", quantity: 2 },
  },
  preview_checkout: {
    prompt: "Preview USD checkout totals with automatic discounts for cart_101",
    capability: "cart_checkout_preview",
    validPayload: { cartId: "cart_101", currency: "USD", includeDiscounts: true },
  },
  inspect_hmr: {
    prompt: "Inspect Cordis HMR status including active fibers",
    capability: "hmr_inspect_status",
    validPayload: { includeFibers: true },
  },
  reload_plugin: {
    prompt: "Reload the analytics plugin and clear recorded errors",
    capability: "hmr_reload_plugin",
    validPayload: { pluginName: "analytics", clearErrors: true },
  },
  apply_coupon: {
    prompt: "Apply coupon DEVREL20 to cart_101",
    capability: "cart_apply_coupon",
    validPayload: { cartId: "cart_101", code: "DEVREL20" },
  },
  estimate_shipping: {
    prompt: "Estimate shipping for cart_101 to US 78701",
    capability: "cart_estimate_shipping",
    validPayload: { cartId: "cart_101", countryCode: "US", postalCode: "78701" },
  },
  create_mandate: {
    prompt: "Create a $250 spend-capped UCP checkout mandate for cart_101 expiring in 15 minutes",
    capability: "ucp_create_mandate",
    validPayload: { cartId: "cart_101", maxTotalUsd: 250, expiresInMinutes: 15 },
  },
  check_inventory: {
    prompt: "Check us-east warehouse stock for SKU-KEYBOARD-01",
    capability: "catalog_check_inventory",
    validPayload: { sku: "SKU-KEYBOARD-01", region: "us-east" },
  },
  list_effects: {
    prompt: "List registered ctx.effect timers for the analytics plugin",
    capability: "diagnostics_list_effects",
    validPayload: { pluginName: "analytics" },
  },
  export_trace: {
    prompt: "Export the last 15 minutes of MCP OTLP traces including sanitized payloads",
    capability: "diagnostics_export_trace",
    validPayload: { lastMinutes: 15, includePayloads: true },
  },
  resize_widget: {
    prompt: "Resize latency-pareto widget to 8 columns and 360px minimum height",
    capability: "widget_resize",
    validPayload: { widgetId: "latency-pareto", colSpan: 8, minHeightPx: 360 },
  },
};

export function buildTaskScenarios(): TaskScenario[] {
  const s = STEP_BANK;
  const scenarios: TaskScenario[] = [
    // 18 quick 1-turn tasks (14 core hot-path + 4 long-tail -> ~78% core)
    { id: "q01", sessionKind: "quick-1-turn", steps: [s.open_dashboard] },
    { id: "q02", sessionKind: "quick-1-turn", steps: [s.read_ui_state] },
    { id: "q03", sessionKind: "quick-1-turn", steps: [s.update_theme] },
    { id: "q04", sessionKind: "quick-1-turn", steps: [s.render_chart] },
    { id: "q05", sessionKind: "quick-1-turn", steps: [s.add_item] },
    { id: "q06", sessionKind: "quick-1-turn", steps: [s.preview_checkout] },
    { id: "q07", sessionKind: "quick-1-turn", steps: [s.open_dashboard] },
    { id: "q08", sessionKind: "quick-1-turn", steps: [s.read_ui_state] },
    { id: "q09", sessionKind: "quick-1-turn", steps: [s.update_theme] },
    { id: "q10", sessionKind: "quick-1-turn", steps: [s.render_chart] },
    { id: "q11", sessionKind: "quick-1-turn", steps: [s.add_item] },
    { id: "q12", sessionKind: "quick-1-turn", steps: [s.preview_checkout] },
    { id: "q13", sessionKind: "quick-1-turn", steps: [s.read_ui_state] },
    { id: "q14", sessionKind: "quick-1-turn", steps: [s.render_chart] },
    { id: "q15", sessionKind: "quick-1-turn", steps: [s.inspect_hmr] },
    { id: "q16", sessionKind: "quick-1-turn", steps: [s.apply_coupon] },
    { id: "q17", sessionKind: "quick-1-turn", steps: [s.check_inventory] },
    { id: "q18", sessionKind: "quick-1-turn", steps: [s.export_trace] },

    // 12 workflow 4-turn tasks (mix of core-only and core + 1 long-tail)
    {
      id: "w01",
      sessionKind: "workflow-4-turn",
      steps: [s.open_dashboard, s.read_ui_state, s.update_theme, s.render_chart],
    },
    {
      id: "w02",
      sessionKind: "workflow-4-turn",
      steps: [s.add_item, s.preview_checkout, s.update_theme, s.render_chart],
    },
    {
      id: "w03",
      sessionKind: "workflow-4-turn",
      steps: [s.open_dashboard, s.add_item, s.apply_coupon, s.preview_checkout],
    },
    {
      id: "w04",
      sessionKind: "workflow-4-turn",
      steps: [s.open_dashboard, s.read_ui_state, s.render_chart, s.resize_widget],
    },
    {
      id: "w05",
      sessionKind: "workflow-4-turn",
      steps: [s.add_item, s.estimate_shipping, s.preview_checkout, s.create_mandate],
    },
    {
      id: "w06",
      sessionKind: "workflow-4-turn",
      steps: [s.open_dashboard, s.inspect_hmr, s.reload_plugin, s.render_chart],
    },
    {
      id: "w07",
      sessionKind: "workflow-4-turn",
      steps: [s.read_ui_state, s.update_theme, s.render_chart, s.read_ui_state],
    },
    {
      id: "w08",
      sessionKind: "workflow-4-turn",
      steps: [s.check_inventory, s.add_item, s.preview_checkout, s.update_theme],
    },
    {
      id: "w09",
      sessionKind: "workflow-4-turn",
      steps: [s.open_dashboard, s.render_chart, s.update_theme, s.read_ui_state],
    },
    {
      id: "w10",
      sessionKind: "workflow-4-turn",
      steps: [s.add_item, s.add_item, s.preview_checkout, s.open_dashboard],
    },
    {
      id: "w11",
      sessionKind: "workflow-4-turn",
      steps: [s.inspect_hmr, s.list_effects, s.reload_plugin, s.read_ui_state],
    },
    {
      id: "w12",
      sessionKind: "workflow-4-turn",
      steps: [s.open_dashboard, s.read_ui_state, s.add_item, s.preview_checkout],
    },

    // 6 deep 10-turn sessions (multi-step app iteration + commerce + diagnostics)
    {
      id: "d01",
      sessionKind: "deep-10-turn",
      steps: [
        s.open_dashboard,
        s.read_ui_state,
        s.render_chart,
        s.resize_widget,
        s.update_theme,
        s.read_ui_state,
        s.inspect_hmr,
        s.reload_plugin,
        s.render_chart,
        s.read_ui_state,
      ],
    },
    {
      id: "d02",
      sessionKind: "deep-10-turn",
      steps: [
        s.open_dashboard,
        s.check_inventory,
        s.add_item,
        s.add_item,
        s.apply_coupon,
        s.estimate_shipping,
        s.preview_checkout,
        s.create_mandate,
        s.update_theme,
        s.render_chart,
      ],
    },
    {
      id: "d03",
      sessionKind: "deep-10-turn",
      steps: [
        s.open_dashboard,
        s.read_ui_state,
        s.update_theme,
        s.render_chart,
        s.read_ui_state,
        s.add_item,
        s.preview_checkout,
        s.update_theme,
        s.render_chart,
        s.read_ui_state,
      ],
    },
    {
      id: "d04",
      sessionKind: "deep-10-turn",
      steps: [
        s.open_dashboard,
        s.inspect_hmr,
        s.list_effects,
        s.reload_plugin,
        s.inspect_hmr,
        s.read_ui_state,
        s.render_chart,
        s.update_theme,
        s.export_trace,
        s.read_ui_state,
      ],
    },
    {
      id: "d05",
      sessionKind: "deep-10-turn",
      steps: [
        s.add_item,
        s.preview_checkout,
        s.read_ui_state,
        s.update_theme,
        s.render_chart,
        s.add_item,
        s.preview_checkout,
        s.read_ui_state,
        s.render_chart,
        s.open_dashboard,
      ],
    },
    {
      id: "d06",
      sessionKind: "deep-10-turn",
      steps: [
        s.open_dashboard,
        s.read_ui_state,
        s.add_item,
        s.apply_coupon,
        s.preview_checkout,
        s.render_chart,
        s.resize_widget,
        s.update_theme,
        s.read_ui_state,
        s.preview_checkout,
      ],
    },
  ];
  return scenarios;
}
