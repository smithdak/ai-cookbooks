"""Standardized metrics envelope writer matching schemas/metrics.schema.json."""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def percentile(values: list[float], p: float) -> float:
    """Compute linear-interpolated percentile (0 <= p <= 100)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (p / 100.0) * (len(ordered) - 1)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return float(ordered[low] * (1.0 - weight) + ordered[high] * weight)


def estimate_cost_usd(
    input_tokens: float,
    output_tokens: float,
    input_per_1m_usd: float,
    output_per_1m_usd: float,
) -> float:
    return round(
        (input_tokens / 1_000_000.0) * input_per_1m_usd
        + (output_tokens / 1_000_000.0) * output_per_1m_usd,
        6,
    )


def dataset_hash(payload: Any) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return f"sha256:{hashlib.sha256(canonical).hexdigest()[:16]}"


def current_git_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or "uncommitted"
    except Exception:
        return "uncommitted"


@dataclass
class DatasetInfo:
    name: str
    cases: int
    hash: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"name": self.name, "cases": self.cases}
        if self.hash:
            out["hash"] = self.hash
        return out


@dataclass
class VariantResult:
    name: str
    provider: str
    model_exact: str
    metrics: dict[str, float | int | str | bool]
    config: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "name": self.name,
            "provider": self.provider,
            "model_exact": self.model_exact,
            "metrics": self.metrics,
        }
        if self.config:
            out["config"] = self.config
        return out


@dataclass
class BenchmarkRun:
    benchmark_id: str
    run_id: str
    dataset: DatasetInfo
    variants: list[VariantResult]
    mode: str = "offline-fixture"
    git_sha: str | None = None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": "1.0",
            "benchmark_id": self.benchmark_id,
            "run_id": self.run_id,
            "git_sha": self.git_sha or current_git_sha(),
            "mode": self.mode,
            "dataset": self.dataset.to_dict(),
            "variants": [v.to_dict() for v in self.variants],
        }
        if self.notes:
            payload["notes"] = self.notes
        return payload


def format_summary_markdown(run: BenchmarkRun) -> str:
    lines = [
        f"# Run Summary: `{run.benchmark_id}` ({run.run_id})",
        "",
        f"- **Mode:** `{run.mode}`",
        f"- **Dataset:** `{run.dataset.name}` ({run.dataset.cases} cases)",
        "",
        "| Variant | Provider | Model | Pass Rate | p50 Latency (ms) | Avg Input Tokens | Cost / Task (USD) |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for v in run.variants:
        m = v.metrics
        pass_rate = f"{float(m.get('pass_rate', 0.0)) * 100:.1f}%"
        p50 = f"{float(m.get('p50_latency_ms', 0.0)):.1f}"
        in_tok = f"{float(m.get('avg_input_tokens', 0.0)):.0f}"
        cost = f"${float(m.get('cost_per_task_usd', 0.0)):.5f}"
        lines.append(
            f"| `{v.name}` | `{v.provider}` | `{v.model_exact}` | {pass_rate} | {p50} | {in_tok} | {cost} |"
        )
    if run.notes:
        lines.extend(["", f"**Notes:** {run.notes}"])
    lines.append("")
    return "\n".join(lines)


def write_run_artifacts(run: BenchmarkRun, run_dir: Path) -> tuple[Path, Path]:
    run_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = run_dir / "metrics.json"
    summary_path = run_dir / "summary.md"
    metrics_path.write_text(
        json.dumps(run.to_dict(), indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    summary_path.write_text(
        format_summary_markdown(run),
        encoding="utf-8",
        newline="\n",
    )
    return metrics_path, summary_path
