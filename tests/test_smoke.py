from __future__ import annotations

import json

from sota_real_llm_local_best import __version__
from sota_real_llm_local_best.cli.main import main
from sota_real_llm_local_best.paths import data_dir, docs_dir, methods_dir, qa_set_path, repo_root, shared_outputs_dir
from sota_real_llm_local_best.qa import judge
from sota_real_llm_local_best.registry import list_specs
from sota_real_llm_local_best.summary import collect_metrics
from sota_real_llm_local_best.types import MethodResult


def test_version():
    assert __version__


def test_paths_point_into_repo():
    root = repo_root()
    assert (root / "README.md").is_file()
    assert data_dir().is_dir()
    assert docs_dir().is_dir()
    assert methods_dir().is_dir()
    assert shared_outputs_dir().is_dir()
    assert qa_set_path().is_file()


def test_method_specs_are_distinct():
    specs = list_specs()
    names = [spec.name for spec in specs]
    ports = [spec.port for spec in specs]
    assert len(set(names)) == len(names)
    assert len(set(ports)) == len(ports)


def test_method_result_roundtrip():
    result = MethodResult(method="demo", dataset="qa72", metrics={"accuracy_thinking": 1.0}, notes="smoke")
    payload = result.to_dict()
    assert payload["metrics"]["accuracy_thinking"] == 1.0
    assert payload["notes"] == "smoke"


def test_judge_number_and_contains():
    assert judge("结果是 512", {"mode": "number", "answers": ["512"]})
    assert judge("63", {"mode": "number", "answers": ["63"]})
    assert not judge("125", {"mode": "number", "answers": ["8"]})
    assert judge("`bd`", {"mode": "contains", "answers": ["bd"]})
    assert judge("东", {"mode": "exact", "answers": ["东"]})


def test_collect_metrics(tmp_path):
    method = tmp_path / "demo"
    (method / "results").mkdir(parents=True)
    (method / "method.json").write_text(
        json.dumps(
            {
                "name": "demo",
                "display_name": "Demo",
                "stage": "main",
                "status": "leaderboard",
                "license": "Apache-2.0",
            }
        ),
        encoding="utf-8",
    )
    (method / "adapter.py").write_text('NAME = "demo"\n', encoding="utf-8")
    (method / "results" / "metrics.json").write_text(
        json.dumps({"qa72": {"metrics": {"n_questions": 72}}}), encoding="utf-8"
    )
    summary = collect_metrics(tmp_path)
    assert summary["methods"]["demo"]["qa72"]["metrics"]["n_questions"] == 72


def test_cli_info(capsys):
    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "sota_real_llm_local_best" in out
    assert "method :" in out
