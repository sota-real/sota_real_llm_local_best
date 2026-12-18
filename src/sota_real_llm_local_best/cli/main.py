"""命令行入口：``sota-real-llm-local-best {info,run,report}``。

- ``info``：打印仓库路径、题库位置与方案（模型 × 端口）清单；
- ``run quality|perf|all``：跑评测，原始结果写 ``docs/metrics/raw/*.json``；``all`` 会顺带汇总并渲染报告；
- ``report``：用已有的原始结果重算 ``methods/*/outputs/metrics.json``、
  ``methods/<method>/results/metrics.json``、``docs/metrics/raw/summary.json`` 与根 ``REPORT.md``。
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .. import __version__
from ..paths import docs_dir, methods_dir, metrics_dir, qa_set_path, repo_root, shared_outputs_dir, weights_dir
from ..perf import run_perf
from ..qa import run_quality
from ..registry import list_specs
from ..report import build_report
from ..summary import build_results, write_results, write_summary


def _load_raw(name: str) -> dict | list:
    path = metrics_dir() / f"{name}.json"
    if not path.is_file():
        raise SystemExit(f"缺少 {path}，先跑 `run {name}`")
    return json.loads(path.read_text(encoding="utf-8"))


def _finalize() -> None:
    quality = _load_raw("quality")
    perf = _load_raw("perf")
    for path in write_results(build_results(quality, perf)):
        print(f"wrote {path.relative_to(repo_root())}")
    print(f"wrote {write_summary().relative_to(repo_root())}")
    print(f"wrote {build_report(quality, perf).relative_to(repo_root())}")


def cmd_info(_: argparse.Namespace) -> int:
    print(f"sota_real_llm_local_best {__version__}")
    print(f"repo   : {repo_root()}")
    print(f"qa set : {qa_set_path()}")
    print(f"docs   : {docs_dir()}")
    print(f"methods: {methods_dir()}")
    print(f"outputs: {shared_outputs_dir()}")
    print(f"weights: {weights_dir()}")
    for spec in list_specs():
        print(f"method : {spec.name} -> http://127.0.0.1:{spec.port}/v1 ({spec.gpu})")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    mode: str = args.mode
    if mode in {"quality", "all"}:
        asyncio.run(run_quality(metrics_dir()))
    if mode in {"perf", "all"}:
        asyncio.run(run_perf(metrics_dir()))
    if mode == "all":
        _finalize()
    else:
        print(f"原始结果已写 docs/metrics/raw/{mode}.json；汇总请跑 `report`")
    return 0


def cmd_report(_: argparse.Namespace) -> int:
    _finalize()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sota-real-llm-local-best", description="本地部署 LLM 服务评测 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="打印路径与方案清单")
    info.set_defaults(func=cmd_info)

    run = sub.add_parser("run", help="跑问答 / 压测并归档")
    run.add_argument("mode", nargs="?", default="all", choices=["quality", "perf", "all"])
    run.set_defaults(func=cmd_run)

    report = sub.add_parser("report", help="用已有原始结果重算汇总指标与 REPORT.md")
    report.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
