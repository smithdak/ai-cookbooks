#!/usr/bin/env python3
"""RD-002: Skill Trigger Precision & Recall Across Catalog Scale (15-80 Skills).

Supports:
  - `--mode offline-fixture` (default): deterministic lexical + negative-boundary baseline
  - `--mode live-api`: real multi-provider evaluation (Gemini, Claude, OpenAI via stdlib HTTP)
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path
from types import ModuleType
from typing import Any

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
from dotenv import load_dotenv


def import_dataset(module_path: Path) -> ModuleType:
    if "rd_002_dataset" in sys.modules:
        return sys.modules["rd_002_dataset"]
    spec = importlib.util.spec_from_file_location("rd_002_dataset", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["rd_002_dataset"] = module
    spec.loader.exec_module(module)
    return module


BENCHMARK_DIR = Path(__file__).resolve().parent
BENCHMARK_ID = "rd-002-skill-trigger-precision"
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9._-]*")

# Blended mid-tier pricing ($ per 1M tokens)
DEFAULT_INPUT_PER_1M = 1.25
DEFAULT_OUTPUT_PER_1M = 5.00
AVG_OUTPUT_TOKENS = 45.0
BASE_SYSTEM_TOKENS = 180.0


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def approx_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4.0))


def render_frontmatter_block(skills: list[Any], style: str) -> str:
    lines: list[str] = []
    for s in skills:
        desc = s.terse_description if style == "terse" else s.bounded_description
        lines.append(f"- {s.name}: {desc}")
    return "\n".join(lines)


class OfflineSkillRouter:
    """Deterministic baseline simulating terse vs. negative-boundary skill triggering."""

    def __init__(self, skills: list[Any], style: str) -> None:
        self.skills = skills
        self.style = style
        self.docs = [
            f"{s.name.replace('-', ' ')} "
            f"{s.terse_description if style == 'terse' else s.bounded_description}"
            for s in skills
        ]
        self.doc_tokens = [tokenize(d) for d in self.docs]
        self.doc_tf = [Counter(toks) for toks in self.doc_tokens]
        self.avg_len = sum(len(t) for t in self.doc_tokens) / max(len(self.doc_tokens), 1)
        df: Counter[str] = Counter()
        for tf in self.doc_tf:
            for term in tf:
                df[term] += 1
        n = len(skills)
        self.idf = {
            term: math.log(1.0 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()
        }

    def score_all(self, prompt: str) -> list[tuple[Any, float]]:
        p_low = prompt.lower()
        q_terms = tokenize(prompt)
        k1 = 1.5
        b = 0.75
        scored: list[tuple[Any, float]] = []

        for skill, toks, tf in zip(self.skills, self.doc_tokens, self.doc_tf, strict=True):
            doc_len = len(toks)
            bm25 = 0.0
            for term in q_terms:
                if term not in tf:
                    continue
                freq = tf[term]
                idf = self.idf.get(term, 0.0)
                denom = freq + k1 * (1.0 - b + b * (doc_len / self.avg_len))
                bm25 += idf * (freq * (k1 + 1.0) / denom)

            if self.style == "bounded":
                # Explicit positive trigger phrases boost precision; negative boundaries veto confusions
                pos_hits = sum(1 for phrase in skill.positive_triggers if phrase in p_low)
                neg_hits = sum(1 for phrase in skill.negative_boundaries if phrase in p_low)
                score = bm25 + (3.2 * pos_hits) - (5.5 * neg_hits)
            else:
                score = bm25

            scored.append((skill, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored

    def predict(self, prompt: str, threshold: float = 3.2) -> str | None:
        ranked = self.score_all(prompt)
        if not ranked:
            return None
        top_skill, top_score = ranked[0]
        return str(top_skill.name) if top_score >= threshold else None

    def preroute(self, prompt: str, top_k: int = 8) -> list[Any]:
        ranked = self.score_all(prompt)
        return [skill for skill, _ in ranked[:top_k]]


def call_live_provider(
    provider: str,
    model: str,
    frontmatter_block: str,
    prompt: str,
) -> tuple[str | None, int, int]:
    """Call Gemini, Claude, or OpenAI REST API using stdlib urllib (zero extra deps)."""
    system_msg = (
        "You are a skill trigger classifier. Given the available skills below and a user request, "
        'respond ONLY with compact JSON: {"selected_skill": "<exact-skill-name-or-null>"}. '
        "Return null if no skill is clearly required.\n\nAvailable skills:\n" + frontmatter_block
    )

    if provider == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set.")
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        body = {
            "systemInstruction": {"parts": [{"text": system_msg}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        in_tok = int(usage.get("promptTokenCount", approx_tokens(system_msg + prompt)))
        out_tok = int(usage.get("candidatesTokenCount", approx_tokens(text)))
    elif provider == "claude":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set.")
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(
                {
                    "model": model,
                    "max_tokens": 128,
                    "temperature": 0,
                    "system": system_msg,
                    "messages": [{"role": "user", "content": prompt}],
                }
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["content"][0]["text"]
        usage = data.get("usage", {})
        in_tok = int(usage.get("input_tokens", approx_tokens(system_msg + prompt)))
        out_tok = int(usage.get("output_tokens", approx_tokens(text)))
    elif provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(
                {
                    "model": model,
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": prompt},
                    ],
                }
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", approx_tokens(system_msg + prompt)))
        out_tok = int(usage.get("completion_tokens", approx_tokens(text)))
    else:
        raise ValueError(f"Unsupported provider: {provider}")

    cleaned = text.strip().removeprefix("```json").removesuffix("```").strip()
    parsed = json.loads(cleaned)
    selected = parsed.get("selected_skill")
    return (str(selected) if selected else None), in_tok, out_tok


def score_predictions(
    cases: list[Any],
    preds: list[str | None],
) -> dict[str, float]:
    exact = 0
    tp = 0
    fp = 0
    fn = 0
    tn = 0
    wrong_skill = 0

    for case, pred in zip(cases, preds, strict=True):
        expected = case.expected_skill
        if pred == expected:
            exact += 1
            if expected is not None:
                tp += 1
            else:
                tn += 1
        elif expected is None and pred is not None:
            fp += 1
        elif expected is not None and pred is None:
            fn += 1
        else:
            # Triggered a DIFFERENT skill than expected -> counts against both precision & recall
            wrong_skill += 1
            fp += 1
            fn += 1

    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    f1 = (2 * precision * recall) / max(precision + recall, 1e-9)
    neg_total = sum(1 for c in cases if c.expected_skill is None)
    false_pos_rate = sum(
        1 for c, p in zip(cases, preds, strict=True) if c.expected_skill is None and p is not None
    ) / max(neg_total, 1)

    return {
        "pass_rate": round(exact / max(len(cases), 1), 4),
        "trigger_precision": round(precision, 4),
        "trigger_recall": round(recall, 4),
        "trigger_f1": round(f1, 4),
        "false_positive_rate": round(false_pos_rate, 4),
        "cross_skill_mistriggers": float(wrong_skill),
    }


def evaluate_variant(
    name: str,
    catalog_size: int,
    style: str,
    cases: list[Any],
    *,
    preroute_top_k: int | None = None,
    mode: str = "offline-fixture",
    provider: str = "provider-agnostic",
    model_exact: str = "offline-bm25-boundary-v1",
) -> VariantResult:
    dataset_mod = import_dataset(BENCHMARK_DIR / "dataset.py")
    skills = dataset_mod.build_skill_catalog(catalog_size)
    eligible_cases = [c for c in cases if c.tier <= catalog_size]
    router = OfflineSkillRouter(skills, style=style)

    preds: list[str | None] = []
    latencies: list[float] = []
    in_tokens_list: list[float] = []
    out_tokens_list: list[float] = []

    full_frontmatter = render_frontmatter_block(skills, style)
    full_fm_tokens = approx_tokens(full_frontmatter)

    for case in eligible_cases:
        with measure_ms() as elapsed:
            if preroute_top_k is not None:
                shortlist = router.preroute(case.prompt, top_k=preroute_top_k)
                candidate_block = render_frontmatter_block(shortlist, style)
                if mode == "live-api":
                    pred, in_tok, out_tok = call_live_provider(
                        provider, model_exact, candidate_block, case.prompt
                    )
                else:
                    sub_router = OfflineSkillRouter(shortlist, style=style)
                    pred = sub_router.predict(case.prompt)
                    in_tok = int(
                        BASE_SYSTEM_TOKENS
                        + approx_tokens(candidate_block)
                        + approx_tokens(case.prompt)
                    )
                    out_tok = int(AVG_OUTPUT_TOKENS)
            else:
                if mode == "live-api":
                    pred, in_tok, out_tok = call_live_provider(
                        provider, model_exact, full_frontmatter, case.prompt
                    )
                else:
                    pred = router.predict(case.prompt)
                    in_tok = int(BASE_SYSTEM_TOKENS + full_fm_tokens + approx_tokens(case.prompt))
                    out_tok = int(AVG_OUTPUT_TOKENS)
        latencies.append(elapsed.ms)
        preds.append(pred)
        in_tokens_list.append(float(in_tok))
        out_tokens_list.append(float(out_tok))

    scores = score_predictions(eligible_cases, preds)
    avg_in = round(sum(in_tokens_list) / max(len(in_tokens_list), 1), 1)
    avg_out = round(sum(out_tokens_list) / max(len(out_tokens_list), 1), 1)
    cost = estimate_cost_usd(avg_in, avg_out, DEFAULT_INPUT_PER_1M, DEFAULT_OUTPUT_PER_1M)

    metrics: dict[str, float | int | str | bool] = {
        **scores,
        "p50_latency_ms": round(percentile(latencies, 50), 3),
        "p95_latency_ms": round(percentile(latencies, 95), 3),
        "frontmatter_tokens": full_fm_tokens
        if preroute_top_k is None
        else round(avg_in - BASE_SYSTEM_TOKENS, 1),
        "avg_input_tokens": avg_in,
        "avg_output_tokens": avg_out,
        "cost_per_task_usd": cost,
        "cases_evaluated": len(eligible_cases),
    }

    return VariantResult(
        name=name,
        provider=provider,
        model_exact=model_exact,
        config={
            "catalog_size": catalog_size,
            "style": style,
            "preroute_top_k": preroute_top_k,
        },
        metrics=metrics,
    )


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run RD-002 skill trigger precision benchmark.")
    parser.add_argument("--run-id", default="2026-12-02", help="Run folder under runs/.")
    parser.add_argument(
        "--mode", choices=["offline-fixture", "live-api"], default="offline-fixture"
    )
    parser.add_argument(
        "--provider",
        choices=["provider-agnostic", "gemini", "claude", "openai"],
        default="provider-agnostic",
    )
    parser.add_argument(
        "--model",
        default="offline-bm25-boundary-v1",
        help="Exact model ID (required for live-api).",
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        default=60,
        help="Limit eval cases (useful for cheap live smoke runs).",
    )
    args = parser.parse_args()

    dataset_mod = import_dataset(BENCHMARK_DIR / "dataset.py")
    cases = list(dataset_mod.EVAL_CASES[: args.max_cases])

    variant_specs = [
        ("terse-15-skills", 15, "terse", None),
        ("bounded-15-skills", 15, "bounded", None),
        ("terse-40-skills", 40, "terse", None),
        ("bounded-40-skills", 40, "bounded", None),
        ("terse-80-skills", 80, "terse", None),
        ("bounded-80-skills", 80, "bounded", None),
        ("bounded-80-prerouted-top8", 80, "bounded", 8),
    ]

    variants = [
        evaluate_variant(
            name,
            size,
            style,
            cases,
            preroute_top_k=top_k,
            mode=args.mode,
            provider=args.provider,
            model_exact=args.model,
        )
        for name, size, style, top_k in variant_specs
    ]

    digest = dataset_hash(
        [{"p": c.prompt, "expected": c.expected_skill, "tier": c.tier} for c in cases]
    )
    run = BenchmarkRun(
        benchmark_id=BENCHMARK_ID,
        run_id=args.run_id,
        mode=args.mode,
        dataset=DatasetInfo(
            name=f"enterprise-dxp-mcp-80-skills-{len(cases)}-prompts-v1",
            cases=len(cases),
            hash=digest,
        ),
        variants=variants,
        notes=(
            "Compares terse vs. negative-bounded SKILL.md frontmatter across 15, 40, and 80 skills, "
            "plus top-8 hybrid pre-routing (building on rd-001-tool-search-scaling)."
        ),
    )

    run_dir = BENCHMARK_DIR / "runs" / args.run_id
    metrics_path, summary_path = write_run_artifacts(run, run_dir)
    print(f"Wrote {metrics_path}")
    print(f"Wrote {summary_path}")
    for v in variants:
        m = v.metrics
        print(
            f"  {v.name:28s} pass={float(m['pass_rate']) * 100:5.1f}% "
            f"P={float(m['trigger_precision']) * 100:5.1f}% "
            f"R={float(m['trigger_recall']) * 100:5.1f}% "
            f"FPR={float(m['false_positive_rate']) * 100:4.1f}% "
            f"in_tok={float(m['avg_input_tokens']):6.1f} "
            f"cost=${float(m['cost_per_task_usd']):.5f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
