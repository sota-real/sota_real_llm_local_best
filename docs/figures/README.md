# 共享汇总图

README 与 `REPORT.md` 引用的图都放这里；`INDEX.md` 由 `python scripts/make_figures.py` 生成。

## 当前图件

| 文件 | 内容 | 生成者 |
|---|---|---|
| `quality.png` | 四组（模型 × 模式）问答正确率柱状图 | `src/.../report.py::_charts` |
| `throughput.png` | 输出吞吐 vs 并发（实线=非思考，虚线=思考） | 同上 |
| `ttft.png` | TTFT p95 vs 并发 | 同上 |

## 规则

1. 方案顺序固定：先 Qwen3.8-27B-FP8，后 Qwen4-35B-A3B-FP8；思考模式用虚线区分，配色在各图间保持一致；
2. 图注写清「横轴是什么、每条线是什么、要证明什么」，不要只写文件名；
3. 图由 `run all` / `report` 覆盖生成，不要手改；移动 / 重命名后跑 `python scripts/make_figures.py` 查断链；
4. 中间过程图不要放这里，放 `methods/<name>/outputs/`（已 gitignore）。
