"""把 raw 题库整理成统一格式，并写 processed manifest。

本项目的 ``normalize()`` 做两件事：
1. 校验 ``data/raw/qa_set.jsonl`` 的字段（id / category / question / answers / mode）；
2. 落成 ``data/processed/qa72.jsonl``（评测脚本优先读它），并写 ``MANIFEST.json`` 记录行数。

用法：
    python scripts/build_dataset.py
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("id", "category", "question", "answers", "mode")
TARGET_NAME = "qa72.jsonl"


def normalize(raw: Path, out: Path) -> list[dict]:
    """raw/qa_set.jsonl → processed/qa72.jsonl（不改写 raw/）。"""
    source = raw / "qa_set.jsonl"
    if not source.is_file():
        raise SystemExit(f"找不到 {source}；题库为项目自建，请从版本库恢复")

    rows: list[dict] = []
    with source.open(encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            missing = [key for key in REQUIRED if key not in item]
            if missing:
                raise SystemExit(f"{source}:{lineno} 缺字段 {missing}")
            rows.append(item)

    out.mkdir(parents=True, exist_ok=True)
    (out / TARGET_NAME).write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8"
    )
    return [{"step": f"qa_set.jsonl -> {TARGET_NAME}", "rows": len(rows), "path": f"processed/{TARGET_NAME}"}]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="构建统一格式数据集")
    parser.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    parser.add_argument("--out", default=str(ROOT / "data" / "processed"))
    args = parser.parse_args(argv)

    raw, out = Path(args.raw), Path(args.out)
    target = out / TARGET_NAME
    steps = normalize(raw, out)
    manifest = {
        "built": date.today().isoformat(),
        "dataset": "qa72",
        "rows": steps[0]["rows"],
        "file": str(target.relative_to(ROOT)),
        "steps": steps,
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"rows   : {manifest['rows']}")
    print(f"wrote  : {target.relative_to(ROOT)}")
    print(f"wrote  : {(out / 'MANIFEST.json').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
