"""Thin shared utilities for reproducible benchmarks and golden paths."""

from cookbook_kit.metrics import (
    BenchmarkRun,
    DatasetInfo,
    VariantResult,
    dataset_hash,
    estimate_cost_usd,
    format_summary_markdown,
    percentile,
    write_run_artifacts,
)
from cookbook_kit.timer import measure_ms

__all__ = [
    "BenchmarkRun",
    "DatasetInfo",
    "VariantResult",
    "dataset_hash",
    "estimate_cost_usd",
    "format_summary_markdown",
    "measure_ms",
    "percentile",
    "write_run_artifacts",
]
