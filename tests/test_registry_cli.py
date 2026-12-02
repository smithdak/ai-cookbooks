from __future__ import annotations

from pathlib import Path

from tools import registry_cli


def test_detect_cycles_catches_loop() -> None:
    graph = {"a": ["b"], "b": ["c"], "c": ["a"]}
    errors = registry_cli.detect_cycles(graph, "builds_on")
    assert len(errors) == 1
    assert "a -> b -> c -> a" in errors[0]


def test_detect_cycles_allows_dag() -> None:
    graph = {"rd-002": ["rd-001"], "rd-001": []}
    assert registry_cli.detect_cycles(graph, "builds_on") == []


def test_strip_notebook_outputs_clean_markdown(tmp_path: Path) -> None:
    nb_path = registry_cli.REPO_ROOT / "devrel" / "dr-mcp-eval-loop" / "walkthrough.ipynb"
    out_path = tmp_path / "walkthrough.md"
    code = registry_cli.main(
        ["strip-nb", str(nb_path), "--out", str(out_path), "--include-text-outputs"]
    )
    assert code == 0
    rendered = out_path.read_text(encoding="utf-8")
    assert "# Inspecting MCP Tool Routing Benchmark Artifacts" in rendered
    assert "```python" in rendered
    assert "Loaded benchmark: rd-001-tool-search-scaling" in rendered


def test_validate_passes_on_repo() -> None:
    assert registry_cli.main(["validate"]) == 0


def test_build_check_passes_when_in_sync() -> None:
    assert registry_cli.main(["build", "--check"]) == 0
