from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

BENCH_PATH = (
    Path(__file__).resolve().parent.parent
    / "benchmarks"
    / "rd-002-skill-trigger-precision"
    / "bench.py"
)


def _load_bench():
    if "rd_002_bench" in sys.modules:
        return sys.modules["rd_002_bench"]
    spec = importlib.util.spec_from_file_location("rd_002_bench", BENCH_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["rd_002_bench"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_bounded_descriptions_outperform_terse_at_80_skills() -> None:
    mod = _load_bench()
    dataset_mod = mod.import_dataset(BENCH_PATH.parent / "dataset.py")
    cases = list(dataset_mod.EVAL_CASES)

    terse = mod.evaluate_variant("terse-80", 80, "terse", cases)
    bounded = mod.evaluate_variant("bounded-80", 80, "bounded", cases)
    prerouted = mod.evaluate_variant("bounded-80-top8", 80, "bounded", cases, preroute_top_k=8)

    assert bounded.metrics["pass_rate"] > terse.metrics["pass_rate"]
    assert bounded.metrics["trigger_f1"] > terse.metrics["trigger_f1"]
    assert prerouted.metrics["avg_input_tokens"] < bounded.metrics["avg_input_tokens"] * 0.35
