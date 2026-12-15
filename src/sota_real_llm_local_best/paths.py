"""统一路径约定（脚本、适配器、测试都从这里取路径）。"""

from __future__ import annotations

import os
from pathlib import Path

ENV_PREFIX = "SOTA_REAL_LLM_LOCAL_BEST"


def repo_root() -> Path:
    """仓库根目录（src/<pkg>/paths.py 往上两级）。"""
    return Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    return repo_root() / "data"


def raw_dir() -> Path:
    return data_dir() / "raw"


def processed_dir() -> Path:
    return data_dir() / "processed"


def qa_set_path() -> Path:
    """题库文件：优先 build_dataset 产出的 processed/qa72.jsonl，缺失时用 raw/qa_set.jsonl。"""
    processed = processed_dir() / "qa72.jsonl"
    return processed if processed.is_file() else raw_dir() / "qa_set.jsonl"


def outputs_dir() -> Path:
    return repo_root() / "outputs"


def docs_dir() -> Path:
    return repo_root() / "docs"


def figures_dir() -> Path:
    return docs_dir() / "figures"


def metrics_dir() -> Path:
    """跨方案汇总 / 原始运行结果的归档目录（docs/metrics/raw）。"""
    return docs_dir() / "metrics" / "raw"


def methods_dir() -> Path:
    return docs_dir() / "methods"


def report_path() -> Path:
    return repo_root() / "REPORT.md"


def weights_dir() -> Path:
    """权重目录，可用环境变量覆盖（默认 <repo>/weights）。"""
    override = os.environ.get(f"{ENV_PREFIX}_WEIGHTS")
    return Path(override).expanduser() if override else repo_root() / "weights"
