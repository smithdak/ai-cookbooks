#!/usr/bin/env python3
"""RD-001: Dynamic Hybrid Tool Search vs. Full Schema Injection benchmark.

Deterministic offline harness measuring candidate recall, retrieval latency,
estimated schema token footprint, and per-task prompt cost across 120 tools.
"""

from __future__ import annotations

import argparse
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from cookbook_kit import (
    BenchmarkRun,
    DatasetInfo,
    VariantResult,
    dataset_hash,
    estimate_cost_usd,
    measure_ms,
    percentile,
    write_run_artifacts,
)

BENCHMARK_DIR = Path(__file__).resolve().parent
BENCHMARK_ID = "rd-001-tool-search-scaling"
TOKEN_RE = re.compile(r"[a-z0-9]+")

# Representative blended mid-tier frontier pricing (USD per 1M tokens)
MODEL_PRICING_INPUT_PER_1M = 1.25
MODEL_PRICING_OUTPUT_PER_1M = 5.00
AVG_OUTPUT_TOKENS = 180.0
USER_PROMPT_TOKENS = 220.0
SCHEMA_TOKENS_PER_TOOL = 125.0


@dataclass(frozen=True)
class ToolDef:
    name: str
    domain: str
    description: str
    tags: tuple[str, ...]
    pinned: bool = False

    @property
    def document_text(self) -> str:
        return (
            f"{self.name.replace('_', ' ')} {self.domain} {self.description} {' '.join(self.tags)}"
        )


@dataclass(frozen=True)
class EvalQuery:
    query: str
    expected_tool: str


DOMAINS: dict[str, list[tuple[str, str, tuple[str, ...]]]] = {
    "billing": [
        (
            "create_invoice",
            "Create and issue a customer invoice for line items",
            ("stripe", "charge", "payment"),
        ),
        (
            "refund_charge",
            "Issue a full or partial refund for a settled payment",
            ("reimburse", "credit", "stripe"),
        ),
        (
            "list_subscriptions",
            "List active and past-due recurring billing plans",
            ("mrr", "plan", "renewal"),
        ),
        (
            "cancel_subscription",
            "Cancel a recurring customer subscription at period end",
            ("churn", "stop", "plan"),
        ),
        (
            "get_balance",
            "Fetch current merchant payout balance and pending funds",
            ("ledger", "payout", "cash"),
        ),
        (
            "update_payment_method",
            "Attach or replace a customer default credit card",
            ("card", "billing", "source"),
        ),
        (
            "export_tax_report",
            "Export VAT and sales tax ledger entries by quarter",
            ("accounting", "gst", "csv"),
        ),
        (
            "apply_coupon",
            "Apply a promotional discount code to an active subscription",
            ("promo", "voucher", "discount"),
        ),
        (
            "retry_failed_invoice",
            "Retry payment collection on an overdue invoice",
            ("dunning", "collection", "overdue"),
        ),
        (
            "get_usage_meter",
            "Read metered API usage totals for usage-based billing",
            ("quota", "metering", "tokens"),
        ),
    ],
    "github": [
        (
            "open_pull_request",
            "Create a new pull request from a feature branch",
            ("pr", "merge", "git"),
        ),
        (
            "list_open_issues",
            "Search and filter open repository bug reports and issues",
            ("tickets", "bugs", "triage"),
        ),
        (
            "get_pr_diff",
            "Fetch unified file diffs and review comments for a pull request",
            ("patch", "review", "changes"),
        ),
        (
            "trigger_workflow",
            "Dispatch a GitHub Actions CI workflow run manually",
            ("actions", "pipeline", "ci"),
        ),
        (
            "create_release_tag",
            "Publish a versioned GitHub release with changelog notes",
            ("semver", "deploy", "tag"),
        ),
        (
            "assign_reviewer",
            "Request code review from teammates or CODEOWNERS",
            ("approval", "review", "pr"),
        ),
        (
            "get_commit_status",
            "Inspect CI check runs and build status for a commit SHA",
            ("checks", "tests", "sha"),
        ),
        (
            "close_stale_issue",
            "Close an inactive issue with a resolution comment",
            ("cleanup", "triage", "issue"),
        ),
        (
            "search_codebase",
            "Search source files across repositories by symbol or string",
            ("grep", "code", "find"),
        ),
        (
            "protect_branch",
            "Configure branch protection and required status checks",
            ("main", "policy", "security"),
        ),
    ],
    "slack": [
        (
            "post_channel_message",
            "Send a formatted notification message into a Slack channel",
            ("chat", "notify", "broadcast"),
        ),
        (
            "reply_in_thread",
            "Post a follow-up reply inside an existing Slack thread",
            ("discussion", "comment", "thread"),
        ),
        (
            "search_messages",
            "Search workspace Slack history by keyword, channel, or author",
            ("lookup", "archive", "chat"),
        ),
        (
            "create_incident_channel",
            "Create a dedicated war-room channel for an active outage",
            ("sev1", "oncall", "bridge"),
        ),
        (
            "upload_snippet",
            "Upload a log excerpt or CSV attachment to a Slack channel",
            ("file", "attachment", "logs"),
        ),
        (
            "list_channel_members",
            "Return user profiles currently in a specific Slack channel",
            ("roster", "users", "team"),
        ),
        (
            "set_channel_topic",
            "Update the header topic banner of a Slack channel",
            ("status", "announcement", "topic"),
        ),
        (
            "schedule_reminder",
            "Schedule a delayed Slack reminder ping for a user or channel",
            ("cron", "followup", "ping"),
        ),
        (
            "add_reaction",
            "Add an emoji reaction to acknowledge a Slack message",
            ("ack", "emoji", "triage"),
        ),
        (
            "get_thread_context",
            "Fetch all replies in a Slack thread for summarization",
            ("transcript", "history", "thread"),
        ),
    ],
    "postgres": [
        (
            "run_readonly_sql",
            "Execute a parameterized read-only SELECT query against Postgres",
            ("sql", "database", "query"),
        ),
        (
            "explain_query_plan",
            "Run EXPLAIN ANALYZE to diagnose slow SQL query execution",
            ("index", "performance", "planner"),
        ),
        (
            "list_table_schemas",
            "Inspect tables, columns, foreign keys, and data types",
            ("ddl", "catalog", "schema"),
        ),
        (
            "check_active_locks",
            "Inspect blocking database locks and long-running transactions",
            ("deadlock", "pg_stat", "contention"),
        ),
        (
            "get_table_bloat",
            "Measure dead tuples and autovacuum lag per Postgres table",
            ("vacuum", "storage", "maintenance"),
        ),
        (
            "list_slow_queries",
            "Read top slow statements from pg_stat_statements",
            ("latency", "profiling", "sql"),
        ),
        (
            "check_replication_lag",
            "Measure standby read-replica replay delay in bytes and seconds",
            ("replica", "wal", "ha"),
        ),
        (
            "export_query_csv",
            "Stream results of a safe SELECT query to a CSV file",
            ("report", "extract", "csv"),
        ),
        (
            "check_connection_pool",
            "Inspect active, idle, and waiting database client connections",
            ("pgbouncer", "pool", "limits"),
        ),
        (
            "verify_migration_state",
            "Check applied schema migration versions in the database",
            ("alembic", "prisma", "migrations"),
        ),
    ],
    "kubernetes": [
        (
            "list_failing_pods",
            "List pods in CrashLoopBackOff, OOMKilled, or Pending states",
            ("k8s", "containers", "health"),
        ),
        (
            "fetch_pod_logs",
            "Stream recent stdout and stderr logs from a pod container",
            ("logs", "debug", "container"),
        ),
        (
            "scale_deployment",
            "Adjust replica count for a Kubernetes deployment",
            ("replicas", "autoscale", "capacity"),
        ),
        (
            "rollback_deployment",
            "Revert a Kubernetes deployment to its previous healthy revision",
            ("undo", "release", "incident"),
        ),
        (
            "describe_node_pressure",
            "Check CPU, memory, and disk pressure across cluster nodes",
            ("nodes", "resources", "capacity"),
        ),
        (
            "list_ingress_routes",
            "Inspect ingress hostnames, TLS certs, and backend services",
            ("routing", "tls", "http"),
        ),
        (
            "get_hpa_status",
            "Inspect HorizontalPodAutoscaler targets and scaling events",
            ("autoscaler", "metrics", "cpu"),
        ),
        (
            "list_recent_events",
            "Fetch warning events in a Kubernetes namespace",
            ("events", "audit", "warnings"),
        ),
        (
            "check_pvc_storage",
            "Inspect PersistentVolumeClaim capacity and mount status",
            ("volumes", "disk", "storage"),
        ),
        (
            "port_forward_service",
            "Open a temporary tunnel to an internal cluster service",
            ("debug", "proxy", "network"),
        ),
    ],
    "jira": [
        (
            "create_jira_ticket",
            "Create a new Jira story, bug, or task in a project",
            ("issue", "backlog", "sprint"),
        ),
        (
            "transition_ticket",
            "Move a Jira issue to In Progress, In Review, or Done",
            ("workflow", "status", "board"),
        ),
        (
            "search_jql",
            "Query Jira tickets using JQL filters and sprint criteria",
            ("backlog", "filter", "jql"),
        ),
        (
            "assign_sprint",
            "Add or move an issue into the active engineering sprint",
            ("planning", "scrum", "sprint"),
        ),
        (
            "add_ticket_comment",
            "Append a progress update or root-cause note to a Jira ticket",
            ("note", "update", "comment"),
        ),
        (
            "link_blocking_issues",
            "Link two Jira issues with blocks or duplicates relationship",
            ("dependency", "triage", "link"),
        ),
        (
            "get_sprint_burndown",
            "Fetch remaining story points and completion rate for a sprint",
            ("velocity", "metrics", "scrum"),
        ),
        (
            "list_epic_children",
            "Retrieve all child tasks rolled up under a Jira epic",
            ("roadmap", "hierarchy", "epic"),
        ),
        (
            "update_story_points",
            "Update effort estimate points on a backlog issue",
            ("estimate", "sizing", "points"),
        ),
        (
            "bulk_label_tickets",
            "Apply taxonomy labels across matching Jira issues",
            ("tags", "triage", "bulk"),
        ),
    ],
    "aws": [
        (
            "list_s3_objects",
            "List objects and storage sizes inside an S3 bucket prefix",
            ("storage", "blob", "bucket"),
        ),
        (
            "get_cloudwatch_metrics",
            "Query CloudWatch time-series metrics for AWS resources",
            ("monitoring", "alarms", "aws"),
        ),
        (
            "inspect_iam_policy",
            "Analyze an IAM role policy for overly permissive actions",
            ("permissions", "least-privilege", "iam"),
        ),
        (
            "list_lambda_errors",
            "Fetch recent AWS Lambda invocation failures and stack traces",
            ("serverless", "functions", "errors"),
        ),
        (
            "check_rds_cpu",
            "Inspect Amazon RDS instance CPU, IOPS, and freeable memory",
            ("database", "rds", "metrics"),
        ),
        (
            "invalidate_cloudfront",
            "Create a CDN cache invalidation path on CloudFront",
            ("cdn", "cache", "purge"),
        ),
        (
            "get_cost_explorer",
            "Break down daily AWS cloud spend by service and tag",
            ("finops", "spend", "billing"),
        ),
        (
            "list_sqs_dlq",
            "Inspect message count and samples in an SQS dead-letter queue",
            ("queue", "retries", "dlq"),
        ),
        (
            "describe_ecs_tasks",
            "List running and stopped tasks in an ECS cluster service",
            ("containers", "fargate", "ecs"),
        ),
        (
            "rotate_secrets_manager",
            "Trigger credential rotation for an AWS Secrets Manager entry",
            ("secrets", "kms", "rotation"),
        ),
    ],
    "analytics": [
        (
            "query_funnel_conversion",
            "Calculate step-by-step signup-to-activation funnel conversion",
            ("growth", "funnel", "product"),
        ),
        (
            "compute_cohort_retention",
            "Build weekly or monthly user retention cohort matrices",
            ("churn", "retention", "cohort"),
        ),
        (
            "get_active_users",
            "Fetch DAU, WAU, and MAU stickiness metrics over a date range",
            ("engagement", "dau", "mau"),
        ),
        (
            "compare_ab_experiment",
            "Compute statistical significance and lift for an A/B test",
            ("experiment", "p-value", "rollout"),
        ),
        (
            "list_top_events",
            "Rank most frequent tracked product telemetry events",
            ("events", "tracking", "posthog"),
        ),
        (
            "detect_metric_anomaly",
            "Flag unexpected spikes or drops in KPI time series",
            ("alert", "outlier", "kpi"),
        ),
        (
            "segment_power_users",
            "Identify high-engagement accounts by feature adoption",
            ("segments", "accounts", "usage"),
        ),
        (
            "export_dashboard_snapshot",
            "Capture a structured metrics summary for weekly exec review",
            ("report", "kpi", "exec"),
        ),
        (
            "measure_feature_adoption",
            "Track adoption percentage after launching a new feature flag",
            ("launch", "flags", "adoption"),
        ),
        (
            "attribute_traffic_sources",
            "Group signups by UTM campaign, referrer, and channel",
            ("marketing", "utm", "attribution"),
        ),
    ],
    "calendar": [
        (
            "find_free_slots",
            "Find overlapping open meeting windows across attendee calendars",
            ("scheduling", "availability", "time"),
        ),
        (
            "create_calendar_event",
            "Book a meeting invite with video link and agenda",
            ("meeting", "invite", "book"),
        ),
        (
            "reschedule_event",
            "Move an existing calendar meeting to a new time slot",
            ("move", "conflict", "calendar"),
        ),
        (
            "cancel_meeting",
            "Cancel a calendar event and notify invited attendees",
            ("delete", "cancel", "invite"),
        ),
        (
            "list_today_agenda",
            "List all scheduled events for today in local timezone",
            ("schedule", "agenda", "today"),
        ),
        (
            "check_out_of_office",
            "Check whether teammates have PTO or out-of-office blocks",
            ("pto", "vacation", "ooo"),
        ),
        (
            "add_meeting_notes_link",
            "Attach a document URL to an upcoming calendar invite",
            ("agenda", "prep", "docs"),
        ),
        (
            "audit_meeting_load",
            "Calculate weekly hours spent in recurring meetings",
            ("focus", "time", "analytics"),
        ),
        (
            "book_conference_room",
            "Reserve an available office conference room resource",
            ("room", "office", "resource"),
        ),
        (
            "set_focus_blocks",
            "Create protected deep-work focus blocks on the calendar",
            ("focus", "busy", "productivity"),
        ),
    ],
    "docs": [
        (
            "search_knowledge_base",
            "Full-text search internal runbooks, RFCs, and wiki articles",
            ("wiki", "notion", "confluence"),
        ),
        (
            "read_runbook",
            "Fetch the full markdown content of an operational runbook",
            ("sop", "incident", "playbook"),
        ),
        (
            "create_rfc_draft",
            "Create a structured technical RFC document from template",
            ("design", "architecture", "spec"),
        ),
        (
            "append_meeting_summary",
            "Append structured action items to a shared project doc",
            ("notes", "minutes", "doc"),
        ),
        (
            "list_stale_docs",
            "Find wiki pages not updated in over 180 days",
            ("hygiene", "outdated", "wiki"),
        ),
        (
            "extract_doc_tables",
            "Parse structured markdown or HTML tables from a document",
            ("parse", "tables", "data"),
        ),
        (
            "update_changelog",
            "Add a new version release note entry to the changelog doc",
            ("release", "notes", "changelog"),
        ),
        (
            "list_recent_edits",
            "Show recently modified team documents and editors",
            ("activity", "changes", "docs"),
        ),
        (
            "export_doc_markdown",
            "Convert a workspace doc page into clean markdown",
            ("export", "markdown", "portable"),
        ),
        (
            "add_doc_comment",
            "Leave an inline review comment on a technical design doc",
            ("feedback", "review", "doc"),
        ),
    ],
    "security": [
        (
            "scan_dependency_cves",
            "Audit project lockfiles for known CVE vulnerabilities",
            ("sbom", "vulnerabilities", "npm"),
        ),
        (
            "lookup_ip_reputation",
            "Enrich a suspicious IP address against threat intel feeds",
            ("ioc", "threat", "siem"),
        ),
        (
            "audit_secret_leaks",
            "Scan recent commits for exposed API keys or private tokens",
            ("secrets", "credentials", "dlp"),
        ),
        (
            "list_privileged_users",
            "Audit workspace admin and super-user role assignments",
            ("rbac", "access", "compliance"),
        ),
        (
            "revoke_api_token",
            "Immediately revoke a compromised service account token",
            ("incident", "revoke", "token"),
        ),
        (
            "check_tls_expiry",
            "Verify TLS certificate expiration dates across public domains",
            ("ssl", "certs", "https"),
        ),
        (
            "query_audit_logs",
            "Search authentication and permission change audit events",
            ("siem", "soc2", "audit"),
        ),
        (
            "verify_cors_headers",
            "Check HTTP security and CORS headers on a production endpoint",
            ("headers", "csp", "web"),
        ),
        (
            "quarantine_compromised_host",
            "Isolate a flagged host from production VPC traffic",
            ("containment", "edr", "soc"),
        ),
        (
            "generate_soc2_evidence",
            "Package access control logs for compliance audit evidence",
            ("compliance", "soc2", "report"),
        ),
    ],
    "crm": [
        (
            "lookup_account_profile",
            "Fetch company CRM record, ARR tier, and owner",
            ("customer", "account", "salesforce"),
        ),
        (
            "log_customer_call",
            "Record call notes and next steps against a CRM deal",
            ("notes", "sales", "activity"),
        ),
        (
            "list_renewal_pipeline",
            "List enterprise contracts renewing within the next 60 days",
            ("renewals", "arr", "forecast"),
        ),
        (
            "update_deal_stage",
            "Advance a sales opportunity to the next pipeline stage",
            ("pipeline", "opportunity", "stage"),
        ),
        (
            "create_support_escalation",
            "Escalate a high-ARR customer bug to engineering",
            ("escalation", "vip", "support"),
        ),
        (
            "search_contacts",
            "Find stakeholder emails and titles at a target organization",
            ("people", "contacts", "leads"),
        ),
        (
            "get_nps_feedback",
            "Retrieve recent customer NPS scores and verbatim comments",
            ("nps", "sentiment", "csat"),
        ),
        (
            "merge_duplicate_leads",
            "Deduplicate and merge matching CRM contact records",
            ("cleanup", "dedupe", "crm"),
        ),
        (
            "attach_proposal_pdf",
            "Link a pricing proposal document to an open opportunity",
            ("quote", "proposal", "deal"),
        ),
        (
            "list_open_tickets_by_account",
            "Show all open support tickets linked to a CRM account",
            ("support", "zendesk", "health"),
        ),
    ],
}

# 48 realistic evaluation queries (4 per domain, intentionally mixing direct and paraphrased language)
EVAL_QUERIES: list[EvalQuery] = [
    # billing
    EvalQuery("reimburse a customer partially for a settled stripe payment", "refund_charge"),
    EvalQuery("pull quarterly VAT and sales tax ledger CSV", "export_tax_report"),
    EvalQuery("retry charging an overdue invoice during dunning", "retry_failed_invoice"),
    EvalQuery("check metered API token usage for usage-based billing", "get_usage_meter"),
    # github
    EvalQuery("fetch file diffs and review comments on a pull request", "get_pr_diff"),
    EvalQuery("manually dispatch a GitHub Actions pipeline run", "trigger_workflow"),
    EvalQuery("check CI test status on a specific commit sha", "get_commit_status"),
    EvalQuery("set up branch protection rules on main", "protect_branch"),
    # slack
    EvalQuery("spin up a war-room channel for a sev1 outage", "create_incident_channel"),
    EvalQuery("pull the full transcript of replies in a slack thread", "get_thread_context"),
    EvalQuery("upload a log file attachment into a slack channel", "upload_snippet"),
    EvalQuery("schedule a delayed followup ping in slack", "schedule_reminder"),
    # postgres
    EvalQuery("run explain analyze on a slow postgres query", "explain_query_plan"),
    EvalQuery("find blocking database locks and deadlock contention", "check_active_locks"),
    EvalQuery("measure standby read replica WAL replay lag", "check_replication_lag"),
    EvalQuery(
        "check pgbouncer connection pool active and waiting clients", "check_connection_pool"
    ),
    # kubernetes
    EvalQuery("find pods stuck in CrashLoopBackOff or OOMKilled", "list_failing_pods"),
    EvalQuery("revert a k8s deployment back to the last healthy revision", "rollback_deployment"),
    EvalQuery("inspect ingress TLS certificates and backend hostnames", "list_ingress_routes"),
    EvalQuery("check HorizontalPodAutoscaler cpu scaling targets", "get_hpa_status"),
    # jira
    EvalQuery("query sprint backlog tickets with JQL filters", "search_jql"),
    EvalQuery("check remaining story points and sprint velocity burndown", "get_sprint_burndown"),
    EvalQuery("link two jira issues where one blocks the other", "link_blocking_issues"),
    EvalQuery("list all child tasks underneath a roadmap epic", "list_epic_children"),
    # aws
    EvalQuery("inspect IAM role policies for overly permissive actions", "inspect_iam_policy"),
    EvalQuery("purge cached paths on CloudFront CDN", "invalidate_cloudfront"),
    EvalQuery("break down daily AWS cloud finops spend by service", "get_cost_explorer"),
    EvalQuery("check messages sitting in an SQS dead letter queue", "list_sqs_dlq"),
    # analytics
    EvalQuery(
        "compute statistical significance p-value for an A/B experiment", "compare_ab_experiment"
    ),
    EvalQuery("build monthly user retention cohort matrix", "compute_cohort_retention"),
    EvalQuery("group signups by UTM campaign and referrer channel", "attribute_traffic_sources"),
    EvalQuery("measure feature flag adoption rate after launch", "measure_feature_adoption"),
    # calendar
    EvalQuery("find overlapping free meeting windows across attendees", "find_free_slots"),
    EvalQuery("check who is on PTO or out of office this week", "check_out_of_office"),
    EvalQuery("calculate how many hours I spend in recurring meetings", "audit_meeting_load"),
    EvalQuery("block protected deep work focus time on my calendar", "set_focus_blocks"),
    # docs
    EvalQuery("read the operational runbook markdown for an incident", "read_runbook"),
    EvalQuery("find outdated wiki pages untouched for 180 days", "list_stale_docs"),
    EvalQuery("draft a new technical RFC architecture spec", "create_rfc_draft"),
    EvalQuery("add release notes to the project changelog", "update_changelog"),
    # security
    EvalQuery("audit lockfiles for known CVE vulnerabilities", "scan_dependency_cves"),
    EvalQuery("enrich a suspicious IP address against threat intel", "lookup_ip_reputation"),
    EvalQuery("check SSL TLS certificate expiry dates on public domains", "check_tls_expiry"),
    EvalQuery("revoke a compromised service account API token immediately", "revoke_api_token"),
    # crm
    EvalQuery(
        "list enterprise contracts up for renewal in the next 60 days", "list_renewal_pipeline"
    ),
    EvalQuery("pull recent customer NPS scores and verbatim sentiment", "get_nps_feedback"),
    EvalQuery("deduplicate and merge matching contact records in CRM", "merge_duplicate_leads"),
    EvalQuery("escalate a VIP high-ARR customer bug to engineering", "create_support_escalation"),
]


def build_catalog() -> list[ToolDef]:
    tools: list[ToolDef] = []
    pinned_names = {"search_knowledge_base", "run_readonly_sql"}
    for domain, items in DOMAINS.items():
        for name, desc, tags in items:
            tools.append(
                ToolDef(
                    name=name,
                    domain=domain,
                    description=desc,
                    tags=tags,
                    pinned=name in pinned_names,
                )
            )
    return tools


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def char_trigrams(text: str) -> Counter[str]:
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    if len(cleaned) < 3:
        return Counter({cleaned: 1})
    return Counter(cleaned[i : i + 3] for i in range(len(cleaned) - 2))


def cosine_sim(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    dot = sum(a[k] * b[k] for k in common)
    if dot == 0:
        return 0.0
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    return dot / (norm_a * norm_b)


class ToolRetriever:
    def __init__(self, tools: list[ToolDef]) -> None:
        self.tools = tools
        self.doc_tokens = [tokenize(t.document_text) for t in tools]
        self.doc_tf = [Counter(toks) for toks in self.doc_tokens]
        self.avg_len = sum(len(t) for t in self.doc_tokens) / max(len(self.doc_tokens), 1)
        df: Counter[str] = Counter()
        for tf in self.doc_tf:
            for term in tf:
                df[term] += 1
        n = len(tools)
        self.idf = {
            term: math.log(1.0 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()
        }
        self.doc_trigrams = [char_trigrams(t.document_text) for t in tools]

    def bm25_scores(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[float]:
        q_terms = tokenize(query)
        scores: list[float] = []
        for toks, tf in zip(self.doc_tokens, self.doc_tf, strict=True):
            doc_len = len(toks)
            score = 0.0
            for term in q_terms:
                if term not in tf:
                    continue
                freq = tf[term]
                idf = self.idf.get(term, 0.0)
                denom = freq + k1 * (1.0 - b + b * (doc_len / self.avg_len))
                score += idf * (freq * (k1 + 1.0) / denom)
            scores.append(score)
        return scores

    def retrieve_bm25(self, query: str, top_k: int) -> list[ToolDef]:
        scores = self.bm25_scores(query)
        ranked = sorted(range(len(self.tools)), key=lambda i: scores[i], reverse=True)
        return self._merge_pinned([self.tools[i] for i in ranked[:top_k]], top_k)

    def retrieve_hybrid(self, query: str, top_k: int) -> list[ToolDef]:
        bm25 = self.bm25_scores(query)
        q_tri = char_trigrams(query)
        tri = [cosine_sim(q_tri, dt) for dt in self.doc_trigrams]

        bm25_rank = {
            idx: rank
            for rank, idx in enumerate(
                sorted(range(len(self.tools)), key=lambda i: bm25[i], reverse=True), start=1
            )
        }
        tri_rank = {
            idx: rank
            for rank, idx in enumerate(
                sorted(range(len(self.tools)), key=lambda i: tri[i], reverse=True), start=1
            )
        }
        # Reciprocal Rank Fusion (RRF) with mild boost toward BM25 precision
        rrf = {
            idx: (1.2 / (20.0 + bm25_rank[idx])) + (1.0 / (20.0 + tri_rank[idx]))
            for idx in range(len(self.tools))
        }
        ranked = sorted(range(len(self.tools)), key=lambda i: rrf[i], reverse=True)
        return self._merge_pinned([self.tools[i] for i in ranked[:top_k]], top_k)

    def _merge_pinned(self, candidates: list[ToolDef], limit: int) -> list[ToolDef]:
        pinned = [t for t in self.tools if t.pinned]
        seen = {t.name for t in pinned}
        merged = list(pinned)
        for tool in candidates:
            if tool.name not in seen:
                merged.append(tool)
                seen.add(tool.name)
            if len(merged) >= limit + len(pinned):
                break
        return merged


def evaluate_strategy(
    name: str,
    retriever: ToolRetriever,
    queries: list[EvalQuery],
    mode: str,
    top_k: int,
) -> VariantResult:
    hits = 0
    latencies: list[float] = []
    tool_counts: list[int] = []

    for case in queries:
        with measure_ms() as elapsed:
            if mode == "full":
                selected = retriever.tools
            elif mode == "bm25":
                selected = retriever.retrieve_bm25(case.query, top_k=top_k)
            elif mode == "hybrid":
                selected = retriever.retrieve_hybrid(case.query, top_k=top_k)
            else:
                raise ValueError(f"Unknown mode: {mode}")
        latencies.append(elapsed.ms)
        tool_counts.append(len(selected))
        if any(t.name == case.expected_tool for t in selected):
            hits += 1

    pass_rate = round(hits / len(queries), 4)
    avg_tools = sum(tool_counts) / len(tool_counts)
    avg_input_tokens = round(USER_PROMPT_TOKENS + avg_tools * SCHEMA_TOKENS_PER_TOOL, 1)
    cost = estimate_cost_usd(
        avg_input_tokens,
        AVG_OUTPUT_TOKENS,
        MODEL_PRICING_INPUT_PER_1M,
        MODEL_PRICING_OUTPUT_PER_1M,
    )

    return VariantResult(
        name=name,
        provider="provider-agnostic",
        model_exact="offline-retriever-v1+blended-1.25-per-1m",
        config={"mode": mode, "top_k": top_k, "catalog_size": len(retriever.tools)},
        metrics={
            "pass_rate": pass_rate,
            "p50_latency_ms": round(percentile(latencies, 50), 3),
            "p95_latency_ms": round(percentile(latencies, 95), 3),
            "avg_tools_injected": round(avg_tools, 2),
            "avg_input_tokens": avg_input_tokens,
            "avg_output_tokens": AVG_OUTPUT_TOKENS,
            "cost_per_task_usd": cost,
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run RD-001 tool search scaling benchmark.")
    parser.add_argument("--run-id", default="2026-12-02", help="Run folder name under runs/.")
    parser.add_argument(
        "--top-k", type=int, default=10, help="Candidate tool budget (excluding pinned)."
    )
    args = parser.parse_args()

    catalog = build_catalog()
    retriever = ToolRetriever(catalog)

    variants = [
        evaluate_strategy("full-schema-120-tools", retriever, EVAL_QUERIES, "full", len(catalog)),
        evaluate_strategy(f"bm25-top-{args.top_k}", retriever, EVAL_QUERIES, "bm25", args.top_k),
        evaluate_strategy(
            f"hybrid-bm25-trigram-top-{args.top_k}", retriever, EVAL_QUERIES, "hybrid", args.top_k
        ),
    ]

    digest = dataset_hash([{"q": c.query, "expected": c.expected_tool} for c in EVAL_QUERIES])
    run = BenchmarkRun(
        benchmark_id=BENCHMARK_ID,
        run_id=args.run_id,
        mode="offline-fixture",
        dataset=DatasetInfo(
            name="enterprise-120-tools-48-queries-v1", cases=len(EVAL_QUERIES), hash=digest
        ),
        variants=variants,
        notes=(
            "Evaluates retrieval recall and schema token cost across 120 tools / 12 domains. "
            "Prompt cost uses blended mid-tier pricing ($1.25/1M in, $5.00/1M out)."
        ),
    )

    run_dir = BENCHMARK_DIR / "runs" / args.run_id
    metrics_path, summary_path = write_run_artifacts(run, run_dir)
    print(f"Wrote {metrics_path}")
    print(f"Wrote {summary_path}")
    for v in variants:
        m = v.metrics
        print(
            f"  {v.name:30s} recall={float(m['pass_rate']) * 100:5.1f}%  "
            f"in_tokens={float(m['avg_input_tokens']):7.1f}  "
            f"p50={float(m['p50_latency_ms']):6.3f}ms  "
            f"cost=${float(m['cost_per_task_usd']):.5f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
