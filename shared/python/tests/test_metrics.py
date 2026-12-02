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


def test_percentile_and_cost() -> None:
    assert percentile([10, 20, 30, 40, 50], 50) == 30.0
    assert percentile([10, 20, 30, 40, 50], 95) == 48.0
    assert estimate_cost_usd(100_000, 10_000, 0.50, 2.00) == 0.07


def test_write_run_artifacts(tmp_path: Path) -> None:
    with measure_ms() as elapsed:
        digest = dataset_hash([{"q": "hello"}])
    assert elapsed.ms >= 0.0
    assert digest.startswith("sha256:")

    run = BenchmarkRun(
        benchmark_id="rd-000-smoke",
        run_id="2026-12-02",
        dataset=DatasetInfo(name="smoke", cases=1, hash=digest),
        variants=[
            VariantResult(
                name="baseline",
                provider="provider-agnostic",
                model_exact="fixture-v1",
                metrics={
                    "pass_rate": 1.0,
                    "p50_latency_ms": 12.5,
                    "avg_input_tokens": 250,
                    "cost_per_task_usd": 0.0001,
                },
            )
        ],
        notes="Smoke test artifact.",
    )
    metrics_path, summary_path = write_run_artifacts(run, tmp_path / "run")
    assert metrics_path.exists()
    assert summary_path.exists()
    assert "100.0%" in summary_path.read_text(encoding="utf-8")
