# 权重

本目录默认不入库。约定：

- 方案专属权重放 `methods/<name>/weights/`（`paths.method_weights_dir(name)`，已 gitignore），或软链接到已有目录；
- 可用环境变量 `SOTA_REAL_LLM_LOCAL_BEST_WEIGHTS` 指向别处的权重根目录（按 `<root>/<name>/weights` 组织）；
- 来源、大小、许可写进 `docs/upstream/README.md` 与方案 `methods/<name>/paper/README.md`；
- 非商用权重必须在文档里显著标注；
- 本目录 `weights/` 为共享根目录约定（默认不入库），当前无共享权重。
