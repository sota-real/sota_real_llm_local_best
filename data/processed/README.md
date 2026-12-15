# 统一格式数据

由 `python scripts/build_dataset.py` 从 `data/raw/` 生成：

| 文件 | 内容 |
|---|---|
| `qa72.jsonl` | 校验过字段的题库（与 `data/raw/qa_set.jsonl` 内容一致，仅供评测读取） |
| `MANIFEST.json` | 行数、构建日期、步骤记录 |

- 评测脚本优先读 `data/processed/qa72.jsonl`，缺失时回退 `data/raw/qa_set.jsonl`（见 `src/.../paths.py::qa_set_path`）；
- 不要手工修改本目录；改题库请改 `data/raw/qa_set.jsonl` 后重跑脚本，并同步更新 `SOURCES.json` 的 sha256。
