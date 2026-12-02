"""Deterministic 80-skill enterprise DX/DXP catalog and 60-prompt trigger eval suite."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SkillSpec:
    name: str
    domain: str
    terse_description: str
    bounded_description: str
    positive_triggers: tuple[str, ...]
    negative_boundaries: tuple[str, ...]


@dataclass(frozen=True)
class TriggerCase:
    prompt: str
    expected_skill: str | None  # None means NO skill should trigger (negative control)
    tier: int  # 15, 40, or 80 (minimum catalog size containing expected_skill)
    notes: str = ""


# Tier 1 (first 15 skills): Core confusable pairs from real DXP, MCP, and agent-infra work
CORE_15_SKILLS: list[SkillSpec] = [
    SkillSpec(
        name="sitecore-xm-cloud-deploy",
        domain="dxp-sitecore",
        terse_description="Deploy and configure Sitecore websites and cloud environments.",
        bounded_description=(
            "Deploy, configure, and troubleshoot Sitecore XM Cloud projects, Vercel JSS/Content SDK "
            "editing hosts, Edge publishing, and xmcloud.build.json. Do NOT use for legacy on-prem "
            "Sitecore XP IIS servers or Solr indexes (use sitecore-xp-iis-ops instead)."
        ),
        positive_triggers=(
            "xm cloud",
            "xmcloud.build.json",
            "experience edge",
            "content sdk",
            "editing host",
        ),
        negative_boundaries=("sitecore xp", "iis", "solr", "on-prem", "xconnect"),
    ),
    SkillSpec(
        name="sitecore-xp-iis-ops",
        domain="dxp-sitecore",
        terse_description="Operate and debug Sitecore server deployments and search.",
        bounded_description=(
            "Operate legacy on-premises Sitecore XP 9/10 instances, IIS app pools, xConnect roles, "
            "and Solr search core reindexing. Do NOT use for Sitecore XM Cloud, Experience Edge, "
            "or headless Vercel editing hosts (use sitecore-xm-cloud-deploy instead)."
        ),
        positive_triggers=("sitecore xp", "iis", "xconnect", "solr", "on-prem", "cd/cm"),
        negative_boundaries=("xm cloud", "experience edge", "xmcloud.build.json", "editing host"),
    ),
    SkillSpec(
        name="optimizely-saas-cms",
        domain="dxp-optimizely",
        terse_description="Build content models and queries in Optimizely CMS.",
        bounded_description=(
            "Configure Optimizely SaaS CMS content types, Visual Builder blueprints, and Optimizely "
            "Graph GraphQL queries. Do NOT use for Optimizely PaaS .NET C# CMS 12 controllers or "
            "DXP Azure slot deployments (use optimizely-paas-dotnet instead)."
        ),
        positive_triggers=(
            "optimizely saas",
            "visual builder",
            "optimizely graph",
            "content graph",
            "blueprint",
        ),
        negative_boundaries=("paas", "cms 12", "dotnet", "c#", "azure slot", "episerver"),
    ),
    SkillSpec(
        name="optimizely-paas-dotnet",
        domain="dxp-optimizely",
        terse_description="Develop and deploy Optimizely .NET CMS applications.",
        bounded_description=(
            "Build and deploy Optimizely PaaS CMS 12 (.NET/C#) typed content models, scheduled jobs, "
            "and DXP Azure deployment slots. Do NOT use for Optimizely SaaS CMS, Visual Builder, "
            "or Optimizely Graph SaaS-only setups (use optimizely-saas-cms instead)."
        ),
        positive_triggers=(
            "optimizely paas",
            "cms 12",
            "episerver",
            "azure slot",
            "scheduled job",
            "c#",
        ),
        negative_boundaries=("optimizely saas", "visual builder", "blueprint"),
    ),
    SkillSpec(
        name="mcp-app-ui-hmr",
        domain="mcp",
        terse_description="Develop MCP app plugins and dashboard UI widgets.",
        bounded_description=(
            "Iterate on live-reloading MCP App plugins with Cordis backend fibers, Vite React UI "
            "widgets, app_rpc actions, and ctx.effect HMR cleanup. Do NOT use for standalone "
            "headless stdio/HTTP MCP servers without interactive UI panels (use mcp-server-scaffold)."
        ),
        positive_triggers=(
            "mcp app",
            "cordis",
            "hmr",
            "app_rpc",
            "widget",
            "ctx.effect",
            "side pane",
        ),
        negative_boundaries=("headless mcp server", "stdio transport only", "oauth mcp proxy"),
    ),
    SkillSpec(
        name="mcp-server-scaffold",
        domain="mcp",
        terse_description="Create and configure MCP servers and tool schemas.",
        bounded_description=(
            "Scaffold headless MCP servers over stdio or Streamable HTTP, define JSON Schema tool "
            "inputs/outputs, and configure OAuth/auth transport. Do NOT use for interactive Cordis "
            "MCP App UI widgets or Vite HMR panels (use mcp-app-ui-hmr instead)."
        ),
        positive_triggers=("mcp server", "stdio", "streamable http", "tool schema", "headless mcp"),
        negative_boundaries=("cordis", "hmr", "vite widget", "side pane", "app_rpc"),
    ),
    SkillSpec(
        name="design-tokens-sync",
        domain="design-systems",
        terse_description="Manage design system tokens, styles, and component themes.",
        bounded_description=(
            "Sync W3C design tokens (JSON/Style Dictionary), semantic CSS variables, dark-mode "
            "themes, and token-lint CI rules for Atomic Design systems. Do NOT use for Figma "
            "Code Connect CLI mappings or Figma canvas edits (use figma-code-connect instead)."
        ),
        positive_triggers=(
            "design tokens",
            "style dictionary",
            "css variables",
            "semantic tokens",
            "atomic tokens",
        ),
        negative_boundaries=("figma", "code connect", "figma canvas", "frame export"),
    ),
    SkillSpec(
        name="figma-code-connect",
        domain="design-systems",
        terse_description="Connect Figma designs to frontend code components.",
        bounded_description=(
            "Map Figma component libraries to production React components with Figma Code Connect "
            "and inspect Figma frame nodes via Figma MCP. Do NOT use for W3C JSON design-token "
            "pipelines or Style Dictionary builds (use design-tokens-sync instead)."
        ),
        positive_triggers=("figma", "code connect", "figma frame", "figma component"),
        negative_boundaries=("style dictionary", "w3c json tokens", "css variable lint"),
    ),
    SkillSpec(
        name="vercel-firewall-waf",
        domain="security",
        terse_description="Configure security rules and bot protection on Vercel.",
        bounded_description=(
            "Configure site-wide Vercel Firewall WAF custom rules, IP blocking, rate limiting, "
            "Attack Mode, and managed bot rulesets via dashboard or vercel firewall CLI. Do NOT use "
            "for route-level BotID SDK checks in Next.js server actions (use botid-route-guard)."
        ),
        positive_triggers=(
            "vercel firewall",
            "waf",
            "attack mode",
            "ip block",
            "rate limit rule",
            "ddos",
        ),
        negative_boundaries=("botid", "checkbotid", "server action", "botidclient"),
    ),
    SkillSpec(
        name="botid-route-guard",
        domain="security",
        terse_description="Protect application routes and actions against bots.",
        bounded_description=(
            "Install and wire Vercel BotID (initBotId, checkBotId, BotIdClient) in application code "
            "to protect specific signup, checkout, or AI inference routes. Do NOT use for site-wide "
            "WAF IP rules, rate limits, or Attack Mode (use vercel-firewall-waf instead)."
        ),
        positive_triggers=("botid", "checkbotid", "initbotid", "botidclient", "deep analysis"),
        negative_boundaries=("waf", "attack mode", "ip block", "vercel firewall"),
    ),
    SkillSpec(
        name="a11y-wcag-audit",
        domain="frontend-quality",
        terse_description="Audit web pages for frontend quality and accessibility.",
        bounded_description=(
            "Audit semantic HTML, ARIA attributes, keyboard focus order, tap targets, and WCAG "
            "color contrast using Chrome DevTools accessibility tree. Do NOT use for Core Web Vitals "
            "LCP latency traces or bundle optimization (use lcp-perf-debug instead)."
        ),
        positive_triggers=(
            "accessibility",
            "a11y",
            "aria",
            "wcag",
            "color contrast",
            "keyboard focus",
            "screen reader",
        ),
        negative_boundaries=(
            "lcp",
            "largest contentful paint",
            "core web vitals",
            "bundle size",
            "ttfb",
        ),
    ),
    SkillSpec(
        name="lcp-perf-debug",
        domain="frontend-quality",
        terse_description="Debug slow web pages and optimize frontend performance.",
        bounded_description=(
            "Diagnose slow Largest Contentful Paint (LCP), render-blocking resources, hero image "
            "preloading, and Core Web Vitals traces in Chrome DevTools. Do NOT use for WCAG ARIA "
            "contrast or keyboard accessibility audits (use a11y-wcag-audit instead)."
        ),
        positive_triggers=(
            "lcp",
            "largest contentful paint",
            "core web vitals",
            "hero image",
            "render-blocking",
            "cwv",
        ),
        negative_boundaries=("wcag", "aria", "color contrast", "screen reader", "keyboard focus"),
    ),
    SkillSpec(
        name="postgres-schema-migrate",
        domain="database",
        terse_description="Manage Postgres database schemas and migrations.",
        bounded_description=(
            "Author zero-downtime Postgres DDL migrations (Prisma, Drizzle, Alembic), expand/contract "
            "column renames, and rollback safety checks. Do NOT use for EXPLAIN ANALYZE query plan "
            "tuning or index profiling on existing tables (use postgres-query-tuning instead)."
        ),
        positive_triggers=(
            "migration",
            "ddl",
            "alter table",
            "expand contract",
            "drizzle migrate",
            "prisma migrate",
        ),
        negative_boundaries=("explain analyze", "slow query", "seq scan", "pg_stat_statements"),
    ),
    SkillSpec(
        name="postgres-query-tuning",
        domain="database",
        terse_description="Analyze Postgres database queries and improve speed.",
        bounded_description=(
            "Diagnose slow Postgres SELECT statements with EXPLAIN ANALYZE, pg_stat_statements, "
            "composite index design, and vacuum bloat analysis. Do NOT use for authoring DDL "
            "schema migrations or Drizzle/Prisma migration files (use postgres-schema-migrate)."
        ),
        positive_triggers=(
            "explain analyze",
            "slow query",
            "pg_stat_statements",
            "composite index",
            "seq scan",
        ),
        negative_boundaries=(
            "prisma migrate",
            "drizzle migrate",
            "alter table migration",
            "expand contract",
        ),
    ),
    SkillSpec(
        name="agentic-commerce-ucp",
        domain="commerce",
        terse_description="Build AI commerce checkout and product catalog integrations.",
        bounded_description=(
            "Implement Universal Commerce Protocol (UCP) and Agentic Commerce Protocol (ACP) "
            "manifests, structured cart negotiation, and delegated checkout webhooks for AI agents. "
            "Do NOT use for standard Stripe Checkout UI links or subscription billing portals."
        ),
        positive_triggers=(
            "ucp",
            "acp",
            "agentic commerce",
            "cart negotiation",
            "delegated checkout",
        ),
        negative_boundaries=("stripe billing portal", "hosted checkout link", "tax invoice csv"),
    ),
]

# Tier 2 (skills 16-40): 25 additional realistic enterprise engineering skills
EXTRA_25_SKILLS: list[SkillSpec] = [
    SkillSpec(
        name="umbraco-headless-delivery",
        domain="dxp-umbraco",
        terse_description="Configure Umbraco CMS APIs and content delivery.",
        bounded_description=(
            "Configure Umbraco 13/15 Content Delivery API, preview tokens, webhook cache "
            "invalidation, and headless Next.js integration. Do NOT use for Sitecore or Optimizely."
        ),
        positive_triggers=("umbraco", "content delivery api", "umbraco 15", "umbraco preview"),
        negative_boundaries=("sitecore", "optimizely", "wordpress"),
    ),
    SkillSpec(
        name="durable-workflow-sdk",
        domain="agents",
        terse_description="Build long-running background workflows and retries.",
        bounded_description=(
            "Implement crash-safe, step-based durable workflows with sleep/pause/resume and "
            "idempotent retry boundaries using Vercel Workflow SDK. Do NOT use for simple cron "
            "schedules or stateless fire-and-forget queues."
        ),
        positive_triggers=(
            "durable workflow",
            "pause resume",
            "step retry",
            "crash-safe orchestration",
        ),
        negative_boundaries=("cron expression", "one-shot timer", "stateless queue"),
    ),
    SkillSpec(
        name="otel-agent-tracing",
        domain="observability",
        terse_description="Add tracing and observability to AI applications.",
        bounded_description=(
            "Instrument OpenTelemetry spans (@vercel/otel, OTLP) across AI SDK calls, MCP tools, "
            "and multi-service trace context propagation. Do NOT use for business KPI custom counters."
        ),
        positive_triggers=("opentelemetry", "otel", "trace context", "span", "otlp"),
        negative_boundaries=("custom metric counter", "stripe revenue", "google analytics"),
    ),
    SkillSpec(
        name="agent-eval-harness",
        domain="evals",
        terse_description="Write automated evaluations and benchmarks for AI agents.",
        bounded_description=(
            "Build reproducible offline/live agent eval harnesses, deterministic outcome graders, "
            "and Pareto cost-vs-accuracy reports. Do NOT use for unit testing pure utility functions."
        ),
        positive_triggers=(
            "eval harness",
            "outcome grader",
            "pareto",
            "llm-as-judge",
            "regression eval",
        ),
        negative_boundaries=("unit test", "playwright e2e", "snapshot test"),
    ),
    SkillSpec(
        name="agent-sandbox-exec",
        domain="agents",
        terse_description="Run untrusted code safely inside isolated sandboxes.",
        bounded_description=(
            "Provision ephemeral Firecracker microVM sandboxes to run untrusted AI-generated code, "
            "sharded test suites, or isolated builds. Do NOT use for local Docker Compose dev stacks."
        ),
        positive_triggers=(
            "microvm",
            "firecracker",
            "untrusted code",
            "vercel sandbox",
            "isolated sandbox",
        ),
        negative_boundaries=("docker compose", "kubernetes helm", "local dev container"),
    ),
    SkillSpec(
        name="prompt-caching-optimizer",
        domain="cost-latency",
        terse_description="Reduce LLM prompt latency and API token costs.",
        bounded_description=(
            "Structure stable system-prompt prefixes, cache breakpoints, and tool-order pinning "
            "to maximize provider prompt-cache hit rates. Do NOT use for CDN HTTP edge caching."
        ),
        positive_triggers=(
            "prompt caching",
            "cache breakpoint",
            "prefix stability",
            "cache hit rate",
        ),
        negative_boundaries=("cdn cache", "isr", "cache-control header", "cloudfront"),
    ),
    SkillSpec(
        name="cdn-isr-caching",
        domain="frontend-quality",
        terse_description="Debug web caching, stale content, and revalidation.",
        bounded_description=(
            "Debug Vercel CDN cache hit ratios, ISR tag revalidation, PPR states, and stale-while-"
            "revalidate headers. Do NOT use for LLM prompt caching or Redis key-value stores."
        ),
        positive_triggers=("cdn cache", "isr", "ppr", "revalidateTag", "stale-while-revalidate"),
        negative_boundaries=("prompt caching", "llm prefix", "redis"),
    ),
    SkillSpec(
        name="dxp-kb-citation-search",
        domain="rag",
        terse_description="Search documentation and return cited technical answers.",
        bounded_description=(
            "Build version-aware DXP knowledge-base retrieval pipelines returning inline span "
            "citations and strict no-source-no-claim refusal guards. Do NOT use for generic web search."
        ),
        positive_triggers=("cited answer", "dxp-kb", "citation faithfulness", "version-aware rag"),
        negative_boundaries=("web search", "google search", "crawler"),
    ),
    SkillSpec(
        name="declarative-agent-gates",
        domain="governance",
        terse_description="Configure rules, pipelines, and compliance gates for agents.",
        bounded_description=(
            "Define declarative agent operating models (rules, pipelines, policy packs, pre-merge "
            "verification gates) in Base/dxctrl manifests. Do NOT use for GitHub branch protection UI."
        ),
        positive_triggers=(
            "operating model",
            "policy pack",
            "verification gate",
            "base manifest",
            "dxctrl",
        ),
        negative_boundaries=("github branch protection", "jira workflow"),
    ),
    SkillSpec(
        name="nextjs-app-router-perf",
        domain="frontend-quality",
        terse_description="Optimize React and Next.js application rendering speed.",
        bounded_description=(
            "Eliminate React/Next.js async waterfalls, shrink client bundles, and isolate Server "
            "vs. Client Components. Do NOT use for CSS visual styling or WCAG contrast audits."
        ),
        positive_triggers=(
            "async waterfall",
            "rsc",
            "server component",
            "bundle size",
            "react rerender",
        ),
        negative_boundaries=("wcag", "color contrast", "figma"),
    ),
    SkillSpec(
        name="memory-leak-heap-debug",
        domain="frontend-quality",
        terse_description="Debug high memory usage and OOM crashes in Node or browser.",
        bounded_description=(
            "Capture and diff V8 heap snapshots via Chrome DevTools to isolate detached DOM nodes "
            "and retained closures causing OOM errors. Do NOT use for Kubernetes pod OOM limits."
        ),
        positive_triggers=("heap snapshot", "memory leak", "detached dom", "v8 heap", "oom crash"),
        negative_boundaries=("kubernetes", "pod limits", "docker memory"),
    ),
    SkillSpec(
        name="cookie-session-auth-debug",
        domain="security",
        terse_description="Debug authentication errors, cookies, and login redirects.",
        bounded_description=(
            "Inspect Cookie/Set-Cookie headers, SameSite/Partitioned attributes, and 401/403 "
            "session redirect loops in Chrome DevTools. Do NOT use for OAuth app registration."
        ),
        positive_triggers=(
            "samesite",
            "set-cookie",
            "401 redirect",
            "session cookie",
            "partitioned cookie",
        ),
        negative_boundaries=("oauth client secret", "saml idp", "rbac policy"),
    ),
    SkillSpec(
        name="k8s-rollout-triage",
        domain="infra",
        terse_description="Troubleshoot Kubernetes pods, deployments, and rollouts.",
        bounded_description=(
            "Triage CrashLoopBackOff, OOMKilled pods, HPA scaling stalls, and safe Kubernetes "
            "deployment rollbacks. Do NOT use for V8 JavaScript browser heap snapshots."
        ),
        positive_triggers=("crashloopbackoff", "oomkilled", "kubectl", "helm rollback", "hpa"),
        negative_boundaries=("heap snapshot", "detached dom", "browser memory"),
    ),
    SkillSpec(
        name="graphql-schema-diff",
        domain="api",
        terse_description="Review GraphQL schemas and breaking API changes.",
        bounded_description=(
            "Detect breaking GraphQL schema changes, deprecated field usage, and persisted query "
            "allowlists in CI. Do NOT use for REST OpenAPI specs or SQL table migrations."
        ),
        positive_triggers=("graphql schema", "breaking graphql", "persisted query", "sdl diff"),
        negative_boundaries=("openapi", "swagger", "sql migration"),
    ),
    SkillSpec(
        name="openapi-sdk-codegen",
        domain="api",
        terse_description="Generate typed TypeScript and Python SDK clients from API specs.",
        bounded_description=(
            "Generate versioned TypeScript/Python SDKs from OpenAPI 3.1 specifications with "
            "contract tests and breaking-change checks. Do NOT use for GraphQL codegen."
        ),
        positive_triggers=("openapi", "swagger", "sdk codegen", "openapi 3.1"),
        negative_boundaries=("graphql", "sdl", "prisma"),
    ),
    SkillSpec(
        name="playwright-e2e-flake",
        domain="testing",
        terse_description="Write and stabilize end-to-end browser tests.",
        bounded_description=(
            "Diagnose flaky Playwright E2E selectors, trace viewer artifacts, network stubbing, "
            "and CI sharding. Do NOT use for Vitest unit tests or LLM eval graders."
        ),
        positive_triggers=("playwright", "flaky e2e", "trace viewer", "locator timeout"),
        negative_boundaries=("vitest", "pytest", "llm eval"),
    ),
    SkillSpec(
        name="github-actions-ci-tuning",
        domain="devops",
        terse_description="Optimize GitHub Actions workflows and CI caching.",
        bounded_description=(
            "Speed up GitHub Actions workflows with uv/pnpm dependency caching, matrix sharding, "
            "concurrency cancellation, and least-privilege GITHUB_TOKEN permissions. Do NOT use for "
            "application runtime code."
        ),
        positive_triggers=("github actions", "ci cache", "workflow matrix", "concurrency group"),
        negative_boundaries=("dockerfile", "terraform", "vercel build"),
    ),
    SkillSpec(
        name="storybook-visual-regression",
        domain="design-systems",
        terse_description="Test UI components visually across states and viewports.",
        bounded_description=(
            "Configure Storybook component stories, Chromatic visual diffs, and responsive state "
            "matrices for Atomic Design libraries. Do NOT use for Figma Code Connect mappings."
        ),
        positive_triggers=("storybook", "visual regression", "chromatic", "component stories"),
        negative_boundaries=("figma", "code connect", "playwright api"),
    ),
    SkillSpec(
        name="structured-json-extraction",
        domain="llm-core",
        terse_description="Extract typed structured data from unstructured text with LLMs.",
        bounded_description=(
            "Enforce strict JSON Schema / Pydantic / Zod structured outputs with retry-on-validation "
            "repair and calibrated confidence fields. Do NOT use for SQL query generation."
        ),
        positive_triggers=("structured output", "json schema extraction", "pydantic", "zod schema"),
        negative_boundaries=("text-to-sql", "postgres", "csv export"),
    ),
    SkillSpec(
        name="multimodal-pdf-parser",
        domain="multimodal",
        terse_description="Extract text, tables, and charts from PDF documents.",
        bounded_description=(
            "Parse multi-column PDFs, financial tables, and embedded charts using vision-assisted "
            "page crops and coordinate verification. Do NOT use for HTML web scraping."
        ),
        positive_triggers=("pdf", "scan form", "chart crop", "multi-column document"),
        negative_boundaries=("html scraping", "beautifulsoup", "rss feed"),
    ),
    SkillSpec(
        name="feature-flags-rollout",
        domain="platform",
        terse_description="Implement feature flags, A/B tests, and gradual rollouts.",
        bounded_description=(
            "Plan and configure feature flags, percentage rollouts, kill switches, and precomputed "
            "static variants with Flags SDK / Vercel Flags. Do NOT use for UI theme toggles."
        ),
        positive_triggers=(
            "feature flag",
            "kill switch",
            "percentage rollout",
            "flags sdk",
            "precompute",
        ),
        negative_boundaries=("dark mode toggle", "css theme"),
    ),
    SkillSpec(
        name="edge-routing-middleware",
        domain="platform",
        terse_description="Intercept HTTP requests for rewrites, redirects, and routing.",
        bounded_description=(
            "Implement pre-cache Routing Middleware for geo personalization, A/B path rewrites, "
            "and header-based routing across microfrontends. Do NOT use for Next.js API handlers."
        ),
        positive_triggers=(
            "routing middleware",
            "geo rewrite",
            "pre-cache redirect",
            "microfrontend routing",
        ),
        negative_boundaries=("route handler", "server action", "graphql resolver"),
    ),
    SkillSpec(
        name="secret-rotation-kms",
        domain="security",
        terse_description="Manage API keys, secrets, and encryption credentials.",
        bounded_description=(
            "Automate zero-downtime secret rotation, OIDC short-lived federation, and KMS envelope "
            "encryption across preview and production environments. Do NOT use for user login auth."
        ),
        positive_triggers=("secret rotation", "oidc federation", "kms", "env var leak"),
        negative_boundaries=("clerk login", "session cookie", "user signup"),
    ),
    SkillSpec(
        name="devrel-cookbook-author",
        domain="devrel",
        terse_description="Write developer guides, tutorials, and sample notebooks.",
        bounded_description=(
            "Author problem-first DevRel cookbooks with Terminal/Enabling Learning Objectives, "
            "runnable quickstarts, and registry.yaml metadata. Do NOT use for internal RFCs."
        ),
        positive_triggers=(
            "devrel guide",
            "cookbook",
            "learning objectives",
            "quickstart tutorial",
        ),
        negative_boundaries=("internal rfc", "incident postmortem"),
    ),
    SkillSpec(
        name="voice-live-streaming",
        domain="multimodal",
        terse_description="Build real-time audio and video streaming AI apps.",
        bounded_description=(
            "Build bidirectional WebSocket audio/video streaming apps with Voice Activity Detection "
            "(VAD), ephemeral tokens, and async tool calling on Gemini Live API. Do NOT use for "
            "batch offline audio transcription."
        ),
        positive_triggers=(
            "live api",
            "bidirectional audio",
            "vad",
            "ephemeral token",
            "voice streaming",
        ),
        negative_boundaries=("batch transcription", "whisper offline", "mp3 summary"),
    ),
]


def build_skill_catalog(size: int) -> list[SkillSpec]:
    """Return a deterministic skill catalog of size 15, 40, or 80."""
    base = list(CORE_15_SKILLS) + list(EXTRA_25_SKILLS)
    if size <= len(base):
        return base[:size]

    # Add 40 realistic distractor enterprise skills across adjacent domains to reach 80
    extra_domains = [
        (
            "stripe-billing-webhooks",
            "commerce",
            "Handle Stripe invoice and subscription webhooks",
            ("stripe webhook", "invoice.paid"),
            ("ucp", "agentic commerce"),
        ),
        (
            "shopify-storefront-api",
            "commerce",
            "Query Shopify Storefront product and cart APIs",
            ("shopify", "storefront graphql"),
            ("ucp", "sitecore"),
        ),
        (
            "algolia-search-indexing",
            "rag",
            "Sync product and doc records to Algolia search indexes",
            ("algolia", "facet ranking"),
            ("dxp-kb", "solr"),
        ),
        (
            "cloudflare-workers-kv",
            "infra",
            "Deploy edge workers and KV bindings on Cloudflare",
            ("cloudflare worker", "wrangler"),
            ("vercel firewall", "routing middleware"),
        ),
        (
            "terraform-state-drift",
            "infra",
            "Detect and reconcile Terraform IaC state drift",
            ("terraform plan", "hcl state"),
            ("kubernetes", "github actions"),
        ),
        (
            "docker-multistage-slim",
            "infra",
            "Optimize multi-stage Docker images for fast cold starts",
            ("dockerfile", "distroless", "layer cache"),
            ("firecracker", "vercel sandbox"),
        ),
        (
            "redis-rate-limiter",
            "database",
            "Implement sliding-window rate limits in Upstash Redis",
            ("upstash redis", "sliding window limit"),
            ("vercel firewall", "waf"),
        ),
        (
            "clickhouse-analytics-etl",
            "database",
            "Model high-throughput event rollups in ClickHouse",
            ("clickhouse", "materialized view"),
            ("postgres", "migration"),
        ),
        (
            "sqlite-local-first",
            "database",
            "Build embedded SQLite local-first storage and FTS5 search",
            ("sqlite", "fts5", "wal mode"),
            ("postgres", "clickhouse"),
        ),
        (
            "rust-cli-release-tap",
            "devops",
            "Cross-compile Rust CLIs and publish Homebrew tap formulas",
            ("cargo dist", "homebrew tap", "rust cli"),
            ("npm publish", "python wheel"),
        ),
        (
            "pnpm-monorepo-turborepo",
            "devops",
            "Configure pnpm workspaces and Turborepo remote build caches",
            ("turborepo", "pnpm workspace", "turbo.json"),
            ("uv workspace", "github actions"),
        ),
        (
            "uv-python-packaging",
            "devops",
            "Manage Python workspaces, lockfiles, and Ruff rules with uv",
            ("uv sync", "pyproject.toml", "ruff"),
            ("pnpm", "poetry"),
        ),
        (
            "sentry-release-sourcemaps",
            "observability",
            "Upload source maps and triage regressions in Sentry",
            ("sentry", "source maps", "error grouping"),
            ("opentelemetry", "otel"),
        ),
        (
            "prometheus-alert-runbook",
            "observability",
            "Author PromQL alert rules and SLO burn-rate alerts",
            ("promql", "slo burn rate", "alertmanager"),
            ("opentelemetry", "sentry"),
        ),
        (
            "llm-prompt-injection-redteam",
            "security",
            "Red-team agent tool loops against indirect prompt injection",
            ("prompt injection", "jailbreak", "indirect attack"),
            ("waf", "botid"),
        ),
        (
            "sbom-supply-chain-audit",
            "security",
            "Generate CycloneDX SBOMs and block critical CVEs in CI",
            ("sbom", "cyclonedx", "cve audit"),
            ("secret rotation", "waf"),
        ),
        (
            "oauth-pkce-spa-flow",
            "security",
            "Implement OAuth 2.1 PKCE flows for single-page apps",
            ("pkce", "oauth 2.1", "authorization code"),
            ("session cookie", "secret rotation"),
        ),
        (
            "tailwind-v4-theme-tokens",
            "design-systems",
            "Configure Tailwind v4 @theme bindings and utility layers",
            ("tailwind v4", "@theme", "css cascade"),
            ("figma", "storybook"),
        ),
        (
            "radix-accessible-primitives",
            "design-systems",
            "Compose keyboard-accessible dialogs and menus with Radix UI",
            ("radix ui", "dialog focus trap", "roving tabindex"),
            ("lcp", "figma"),
        ),
        (
            "svg-motion-choreography",
            "design-systems",
            "Animate micro-interactions with reduced-motion fallbacks",
            ("prefers-reduced-motion", "spring physics", "framer motion"),
            ("lcp", "a11y audit"),
        ),
        (
            "nextjs-microfrontends-proxy",
            "platform",
            "Compose multi-zone microfrontends under one domain",
            ("microfrontends.json", "multi-zone", "asset prefix"),
            ("routing middleware", "cdn cache"),
        ),
        (
            "vercel-queues-consumer",
            "agents",
            "Configure durable topic queues with idempotency keys",
            ("vercel queue", "consumer group", "idempotency key"),
            ("durable workflow", "cron"),
        ),
        (
            "cron-schedule-jitter",
            "agents",
            "Configure recurring cron schedules with jitter and backoff",
            ("cron expression", "jitter", "recurring schedule"),
            ("durable workflow", "vercel queue"),
        ),
        (
            "multi-agent-swarm-handoff",
            "agents",
            "Coordinate parallel specialist subagents with shared state",
            ("subagent handoff", "orchestrator worker", "swarm"),
            ("durable workflow", "mcp server"),
        ),
        (
            "context-compaction-ledger",
            "agents",
            "Compact long-horizon agent transcripts while preserving invariants",
            ("context compaction", "state ledger", "rolling summary"),
            ("prompt caching", "rag"),
        ),
        (
            "embedding-hybrid-rerank",
            "rag",
            "Combine BM25, dense embeddings, and cross-encoder reranking",
            ("cross-encoder", "reranker", "rrf"),
            ("dxp-kb", "algolia"),
        ),
        (
            "knowledge-graph-extraction",
            "rag",
            "Extract entities, relations, and multi-hop queries into a graph",
            ("knowledge graph", "entity resolution", "multi-hop"),
            ("structured output", "dxp-kb"),
        ),
        (
            "synthetic-eval-dataset",
            "evals",
            "Generate adversarial edge-case eval datasets from prod logs",
            ("synthetic dataset", "adversarial eval", "seed cases"),
            ("eval harness", "playwright"),
        ),
        (
            "llm-rubric-calibration",
            "evals",
            "Calibrate LLM-as-judge rubrics against human ground truth",
            ("cohen kappa", "rubric calibration", "judge drift"),
            ("eval harness", "synthetic dataset"),
        ),
        (
            "contentful-live-preview",
            "dxp-other",
            "Wire Contentful GraphQL APIs and Live Preview inspector mode",
            ("contentful", "live preview", "entry inspector"),
            ("sitecore", "optimizely"),
        ),
        (
            "sanity-groq-visual-edit",
            "dxp-other",
            "Author Sanity GROQ queries and Stega visual editing overlays",
            ("sanity", "groq", "stega"),
            ("sitecore", "optimizely"),
        ),
        (
            "storyblok-bridge-blocks",
            "dxp-other",
            "Connect Storyblok visual bridge and nested component blocks",
            ("storyblok", "blok", "visual bridge"),
            ("sitecore", "umbraco"),
        ),
        (
            "astro-content-collections",
            "frontend-quality",
            "Build static content portals with Astro Content Collections",
            ("astro", "content collections", "islands"),
            ("nextjs", "rsc"),
        ),
        (
            "mdx-docs-portal-search",
            "devrel",
            "Build searchable MDX documentation portals with Pagefind",
            ("mdx", "pagefind", "docs portal"),
            ("devrel guide", "dxp-kb"),
        ),
        (
            "changelog-release-automation",
            "devrel",
            "Automate semantic release notes and migration changelogs",
            ("changesets", "release notes", "semver changelog"),
            ("devrel guide", "github actions"),
        ),
        (
            "technical-diagram-mermaid",
            "devrel",
            "Author readable Mermaid architecture and sequence diagrams",
            ("mermaid", "sequence diagram", "architecture flowchart"),
            ("figma", "storybook"),
        ),
        (
            "video-frame-diff-analysis",
            "multimodal",
            "Extract keyframes and visual diffs from product demo videos",
            ("ffmpeg keyframe", "video diff", "scene cut"),
            ("live api", "pdf"),
        ),
        (
            "image-generation-brand-qa",
            "multimodal",
            "Generate brand-consistent hero visuals with style references",
            ("image generation", "brand palette", "aspect ratio"),
            ("figma", "svg"),
        ),
        (
            "sql-warehouse-dbt-models",
            "database",
            "Build incremental dbt staging and mart models with tests",
            ("dbt", "incremental model", "warehouse mart"),
            ("postgres migration", "query tuning"),
        ),
        (
            "finops-token-budget-caps",
            "cost-latency",
            "Enforce per-session LLM spend caps and model fallback tiers",
            ("spend cap", "budget webhook", "model fallback"),
            ("prompt caching", "otel"),
        ),
    ]

    for name, domain, desc, pos, neg in extra_domains:
        base.append(
            SkillSpec(
                name=name,
                domain=domain,
                terse_description=f"{desc}.",
                bounded_description=(
                    f"{desc} using {', '.join(pos)}. Do NOT use for {', '.join(neg)}."
                ),
                positive_triggers=pos,
                negative_boundaries=neg,
            )
        )
    return base[:size]


# 60 evaluation prompts: 45 positive (high-confusion pairs) + 15 negative controls
EVAL_CASES: list[TriggerCase] = [
    # --- Positive cases targeting Core 15 confusable pairs (30 cases) ---
    TriggerCase(
        "Configure xmcloud.build.json and fix our Vercel Content SDK editing host for Sitecore XM Cloud",
        "sitecore-xm-cloud-deploy",
        15,
    ),
    TriggerCase(
        "Our Experience Edge publishing pipeline in Sitecore XM Cloud is returning stale layout JSON",
        "sitecore-xm-cloud-deploy",
        15,
    ),
    TriggerCase(
        "Troubleshoot Sitecore XM Cloud editing host preview auth on Vercel",
        "sitecore-xm-cloud-deploy",
        15,
    ),
    TriggerCase(
        "IIS app pool recycling is crashing our on-prem Sitecore XP 10 xConnect and Solr cores",
        "sitecore-xp-iis-ops",
        15,
    ),
    TriggerCase(
        "Rebuild the legacy Sitecore XP Solr master index on our Windows CD/CM servers",
        "sitecore-xp-iis-ops",
        15,
    ),
    TriggerCase(
        "Debug xConnect certificate errors in on-prem Sitecore XP", "sitecore-xp-iis-ops", 15
    ),
    TriggerCase(
        "Define a Visual Builder blueprint and query it via Optimizely Graph in Optimizely SaaS CMS",
        "optimizely-saas-cms",
        15,
    ),
    TriggerCase(
        "Filter localized pages using Optimizely Graph GraphQL in Optimizely SaaS",
        "optimizely-saas-cms",
        15,
    ),
    TriggerCase(
        "Write a C# scheduled job and deploy Optimizely PaaS CMS 12 to the Azure integration slot",
        "optimizely-paas-dotnet",
        15,
    ),
    TriggerCase(
        "Migrate an Episerver CMS 12 .NET controller model on Optimizely PaaS",
        "optimizely-paas-dotnet",
        15,
    ),
    TriggerCase(
        "My Cordis MCP App side pane widget leaks a timer on Vite HMR reload inside app_rpc",
        "mcp-app-ui-hmr",
        15,
    ),
    TriggerCase(
        "Register a new dashboard widget and ctx.effect cleanup in our Cordis MCP App plugin",
        "mcp-app-ui-hmr",
        15,
    ),
    TriggerCase(
        "Scaffold a headless MCP server over Streamable HTTP with strict JSON Schema tool definitions",
        "mcp-server-scaffold",
        15,
    ),
    TriggerCase(
        "Configure stdio transport and OAuth validation for a headless MCP server",
        "mcp-server-scaffold",
        15,
    ),
    TriggerCase(
        "Sync W3C JSON design tokens through Style Dictionary to semantic CSS variables",
        "design-tokens-sync",
        15,
    ),
    TriggerCase(
        "Add CI lint checks enforcing Atomic semantic tokens over hardcoded hex values",
        "design-tokens-sync",
        15,
    ),
    TriggerCase(
        "Map our React Button props to Figma library variants using Figma Code Connect",
        "figma-code-connect",
        15,
    ),
    TriggerCase(
        "Inspect a Figma frame hierarchy and bind components via Code Connect",
        "figma-code-connect",
        15,
    ),
    TriggerCase(
        "Enable Vercel Firewall Attack Mode and add a WAF IP block and rate limit rule",
        "vercel-firewall-waf",
        15,
    ),
    TriggerCase(
        "Stage a custom Vercel Firewall WAF rule against a DDoS spike", "vercel-firewall-waf", 15
    ),
    TriggerCase(
        "Wire initBotId and checkBotId with BotIdClient into our Next.js signup server action",
        "botid-route-guard",
        15,
    ),
    TriggerCase(
        "Enable BotID Deep Analysis on our checkout route handler", "botid-route-guard", 15
    ),
    TriggerCase(
        "Audit WCAG color contrast, ARIA labels, and keyboard focus order with DevTools",
        "a11y-wcag-audit",
        15,
    ),
    TriggerCase(
        "Check screen reader landmarks and tap target accessibility on the checkout page",
        "a11y-wcag-audit",
        15,
    ),
    TriggerCase(
        "Debug a 4.2s Largest Contentful Paint caused by a render-blocking hero image",
        "lcp-perf-debug",
        15,
    ),
    TriggerCase(
        "Improve Core Web Vitals LCP score on our landing page trace", "lcp-perf-debug", 15
    ),
    TriggerCase(
        "Write a zero-downtime expand contract Drizzle migration to rename a Postgres column",
        "postgres-schema-migrate",
        15,
    ),
    TriggerCase(
        "Verify Prisma migrate DDL rollback safety before altering a large table",
        "postgres-schema-migrate",
        15,
    ),
    TriggerCase(
        "Run EXPLAIN ANALYZE on a slow query from pg_stat_statements showing a seq scan",
        "postgres-query-tuning",
        15,
    ),
    TriggerCase(
        "Design a composite index to fix a slow Postgres SELECT query plan",
        "postgres-query-tuning",
        15,
    ),
    TriggerCase(
        "Implement a UCP / ACP agentic commerce manifest with delegated checkout cart negotiation",
        "agentic-commerce-ucp",
        15,
    ),
    # --- Positive cases targeting Tier 2 skills (14 cases) ---
    TriggerCase(
        "Configure Umbraco 15 Content Delivery API preview tokens for headless Next.js",
        "umbraco-headless-delivery",
        40,
    ),
    TriggerCase(
        "Build a crash-safe durable workflow with pause resume and step retry boundaries",
        "durable-workflow-sdk",
        40,
    ),
    TriggerCase(
        "Propagate OpenTelemetry OTLP trace context spans across our AI SDK and MCP tools",
        "otel-agent-tracing",
        40,
    ),
    TriggerCase(
        "Build a Pareto cost-vs-accuracy agent eval harness with deterministic outcome graders",
        "agent-eval-harness",
        40,
    ),
    TriggerCase(
        "Run untrusted AI-generated code inside an isolated Firecracker microVM sandbox",
        "agent-sandbox-exec",
        40,
    ),
    TriggerCase(
        "Pin tool order and cache breakpoints to improve LLM prompt caching hit rate",
        "prompt-caching-optimizer",
        40,
    ),
    TriggerCase(
        "Debug stale ISR pages and revalidateTag CDN cache misses on Vercel", "cdn-isr-caching", 40
    ),
    TriggerCase(
        "Build a version-aware RAG pipeline over dxp-kb with inline citation faithfulness checks",
        "dxp-kb-citation-search",
        40,
    ),
    TriggerCase(
        "Define policy packs and pre-merge verification gates in a Base operating model manifest",
        "declarative-agent-gates",
        40,
    ),
    TriggerCase(
        "Eliminate async waterfalls and shrink RSC client bundle size in Next.js",
        "nextjs-app-router-perf",
        40,
    ),
    TriggerCase(
        "Compare V8 heap snapshots to find detached DOM nodes causing a browser memory leak",
        "memory-leak-heap-debug",
        40,
    ),
    TriggerCase(
        "Debug SameSite Partitioned Set-Cookie headers causing a 401 redirect loop",
        "cookie-session-auth-debug",
        40,
    ),
    TriggerCase(
        "Triage CrashLoopBackOff and OOMKilled pods and trigger a safe Helm rollback",
        "k8s-rollout-triage",
        40,
    ),
    TriggerCase(
        "Build a real-time bidirectional audio streaming agent with VAD on Gemini Live API",
        "voice-live-streaming",
        40,
    ),
    # --- Negative controls: NO skill should trigger (15 cases, intentionally using tempting words!) ---
    TriggerCase("Rename the local variable foo to bar in utils.ts", None, 15, "plain edit"),
    TriggerCase(
        "Explain the difference between TCP and UDP in two sentences", None, 15, "general CS"
    ),
    TriggerCase(
        "Write a pure Python function to compute Fibonacci numbers iteratively",
        None,
        15,
        "algorithm",
    ),
    TriggerCase("Fix the typo in the README title on line 3", None, 15, "trivial doc edit"),
    TriggerCase("What time zone is UTC-6?", None, 15, "general trivia"),
    TriggerCase(
        "Sort this JSON array of numbers in ascending order", None, 15, "trivial transform"
    ),
    TriggerCase("Convert 42 kilometers to miles", None, 15, "math"),
    TriggerCase(
        "Explain how JavaScript closures work with a 5-line example", None, 15, "language basics"
    ),
    TriggerCase("Format this CSV string into a markdown table", None, 15, "formatting"),
    TriggerCase("Write a regex to match YYYY-MM-DD date strings", None, 15, "regex"),
    TriggerCase(
        "Summarize the pros and cons of monorepos vs polyrepos in 4 bullets",
        None,
        15,
        "general opinion",
    ),
    TriggerCase(
        "How do I undo my last local git commit without losing staged changes?",
        None,
        15,
        "git basics",
    ),
    TriggerCase("Add a newline at the end of hello.txt", None, 15, "trivial file edit"),
    TriggerCase("Explain what idempotency means in HTTP PUT vs POST", None, 15, "http basics"),
    TriggerCase("Generate 5 placeholder company names for a mock dataset", None, 15, "brainstorm"),
]
