"""图件索引与链接自检。

1. 扫描 docs/figures 下的图片，按前缀分组写 docs/figures/INDEX.md；
2. 检查 README.md / REPORT.md、docs/**/*.md 与 methods/**/*.md 中的本地图片 / 文档链接是否存在。

用法：
    python scripts/make_figures.py
"""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def figure_index(fig_dir: Path) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = defaultdict(list)
    if fig_dir.is_dir():
        for path in sorted(fig_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
                prefix = path.name.split("_", 1)[0].split(".", 1)[0]
                groups[prefix].append(str(path.relative_to(fig_dir)))
    return dict(sorted(groups.items()))


def write_index(fig_dir: Path, groups: dict[str, list[str]]) -> Path:
    lines = ["# 图件索引", "", "由 `scripts/make_figures.py` 生成；命名约定见 [README.md](README.md)。", ""]
    for prefix, files in groups.items():
        lines.append(f"## {prefix}")
        lines.append("")
        lines.extend(f"- `{name}`" for name in files)
        lines.append("")
    target = fig_dir / "INDEX.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


def check_links() -> list[tuple[str, str]]:
    files = [
        ROOT / "README.md",
        ROOT / "REPORT.md",
        *sorted((ROOT / "docs").rglob("*.md")),
        *sorted((ROOT / "methods").rglob("*.md")),
    ]
    bad: list[tuple[str, str]] = []
    for path in files:
        if not path.is_file() or path.name == "INDEX.md" or "_template" in path.parts:
            continue
        for match in LINK_PATTERN.finditer(path.read_text(encoding="utf-8")):
            link = match.group(1).strip()
            if link.startswith(("http", "mailto:", "#")) or "<" in link:
                continue
            link = link.split("#", 1)[0]
            if not link:
                continue
            if not (path.parent / link).resolve().exists():
                bad.append((str(path.relative_to(ROOT)), link))
    return bad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="图件索引与链接自检")
    parser.add_argument("--figures", default=str(ROOT / "docs" / "figures"))
    args = parser.parse_args(argv)

    fig_dir = Path(args.figures)
    fig_dir.mkdir(parents=True, exist_ok=True)
    groups = figure_index(fig_dir)
    target = write_index(fig_dir, groups)
    print(f"figures: {sum(len(v) for v in groups.values())} in {len(groups)} groups")
    print(f"wrote {target.relative_to(ROOT)}")

    bad = check_links()
    for path, link in bad:
        print(f"MISSING {path} -> {link}")
    print(f"broken local links: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
