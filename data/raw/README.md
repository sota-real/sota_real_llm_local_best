# 原始数据

本项目的原始数据只有**自建题库** `qa_set.jsonl`（72 行，每行一道题），随仓库分发；
没有外部下载地址，`SOURCES.json` 记录 sha256 与许可，用于防止文件被误改。

保密 / 内部数据不得进入本目录。

## 题库格式

```json
{"id": 1, "category": "数学推理", "question": "计算 2**3**2 的值（Python 幂运算，右结合）。只回答数字。", "answers": ["512"], "mode": "number"}
```

| 字段 | 说明 |
|---|---|
| `id` | 题号，唯一 |
| `category` | 数学推理 / 逻辑推理 / 代码语义 / 事实细节 / 指令遵循 |
| `question` | 单轮问题 |
| `answers` | 可接受答案列表 |
| `mode` | `number`（数值容差）/ `contains`（关键词包含）/ 其它按精确匹配 |
| `max_tokens` | 可选，非思考模式的单题上限 |

字段级约定见 [docs/io_contract.md](../../docs/io_contract.md) §2。

## SOURCES.json 格式

```json
{
  "dataset": "qa72",
  "items": [
    {
      "id": "qa_set",
      "url": "",
      "path": "raw/qa_set.jsonl",
      "bytes": 13078,
      "sha256": "<hex>",
      "license": "项目自建（随仓库分发，可自由改写）"
    }
  ]
}
```

- `path` 相对 `data/`；
- `sha256` 可用 `python -c "import hashlib,pathlib;print(hashlib.sha256(pathlib.Path('data/raw/qa_set.jsonl').read_bytes()).hexdigest())"` 计算；
- 改题库后必须更新 `bytes` / `sha256`，并重跑全部方案（否则新旧数字不可比）。

## 校验与构建

```bash
python scripts/fetch_data.py --list
python scripts/fetch_data.py --check      # sha256 校验（改了题库会报 MISMATCH）
python scripts/build_dataset.py           # → data/processed/qa72.jsonl + MANIFEST.json
```
