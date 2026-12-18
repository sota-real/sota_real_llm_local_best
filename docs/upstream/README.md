# 上游资料与链接

集中记录各模型的**官方模型卡、权重来源、许可**，便于离线查阅与合规检查。

| 方案 | 上游 | 权重 / 许可 | 本地原文 |
|---|---|---|---|
| `qwen3_8_27b_fp8` | TODO：填官方模型卡链接 | TODO：权重来源 + 许可（商用限制必须写） | `methods/qwen3_8_27b_fp8/paper/`（可选 `UPSTREAM.md`） |
| `qwen4_35b_a3b_fp8` | TODO：填官方模型卡链接 | TODO：权重来源 + 许可（商用限制必须写） | `methods/qwen4_35b_a3b_fp8/paper/`（可选 `UPSTREAM.md`） |

## 规则

1. 官方 README / 模型卡如复制进来，必须**逐字**，并在顶部注明来源与日期；
2. 权重只记录来源与许可，不提交进仓库（方案权重放 `methods/<name>/weights/`，已忽略）；
3. 商用限制（如 Noncommercial）必须在根 README、本页与方案 `paper/README.md` 里同时写明；
4. 端口与 `served-model-name` 属于部署配置，写在 `methods/<name>/adapter.py` 的 `SPEC` 里，不要写在本页。

请求 / 输出的统一口径见 [../io_contract.md](../io_contract.md)。
