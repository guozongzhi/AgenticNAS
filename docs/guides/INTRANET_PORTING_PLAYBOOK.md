# 内网移植实操手册（Clean-Room → 内部 Archai 与私有模型端点）

本手册面向离线/受限内网环境，整合内部安全脱敏边界、从本仓库统一参考实现向**公司内部 Archai `EvolutionParetoSearch`、真实训练/硬件测速管线及内网 OpenCode / Codex / 自研 Harness** 移植的分步清单、适配层骨架、易错点排障以及可直接粘贴给内网 Coding Agent 执行的任务书。

> **安全红线**：移植过程严格单向（外部 clean-room 参考 → 内网工程）。切勿将内部模型源码、真实私有算子名、业务数据集名称或内网实验原始轨迹逆向导出到外部仓库。

---

## 1. 离线搬运最小文件清单与信息边界

### 1.1 最小搬运清单

将 [`demos/agentic_nas_demo/`](../../demos/agentic_nas_demo/) 拷入内网旁路目录即可在本地跑通单测与控制流验证：

| 外部参考文件 | 内网用途 | 是否需要修改 |
| --- | --- | --- |
| [`pareto.py`](../../demos/agentic_nas_demo/pareto.py) | Pareto 支配排序、`hypervolume_2d`、`frontier_crowding_gaps` | 仅需按内部真实目标调整参考点 `ref_quality / ref_latency_ms` 与方向归一化 |
| [`search.py`](../../demos/agentic_nas_demo/search.py) + [`__main__.py`](../../demos/agentic_nas_demo/__main__.py) | 统一单步 `Ask/Tell` 状态机、`llm_ratio` 混合器、双账本与 `results.tsv` | 将搜索空间 3 个钩子替换为内部 `ArchaiSearchSpace` 适配器 |
| [`examples/agent_b_actions.schema.json`](../../demos/agentic_nas_demo/examples/agent_b_actions.schema.json) | 限制 `Agent B` 结构化 JSON 输出的 Schema | 将 `field` 枚举替换为内部允许暴露的脱敏字段名 |
| [`tests/test_demo.py`](../../demos/agentic_nas_demo/tests/test_demo.py) | 状态机、4–10 层边界、回退补位、防越权与双账本契约测试 | 保留并补充内部搜索空间边界单测 |

### 1.2 内部原始日志 vs 可公开 Clean-Room 日志边界

| 数据类型 | 内网原始日志 | 外部公开 Clean-Room 材料 |
| --- | --- | --- |
| 源码和内部算子实现 | 保留 | 严禁导出 |
| 真实私有 op 名称 | 保留 | 替换为脱敏匿名 ID（如 `op_a / op_b`） |
| 完整架构图 | 保留 | 仅公开公共 benchmark 架构 |
| 公司业务任务/数据 | 保留 | 严禁导出或仅按审批范围引用 |
| Agent 动作类别与合法率统计 | 保留 | 可聚合统计 |
| Hypervolume / 预算曲线 | 保留 | 仅在脱敏并获公司审批后导出 |
| 内部系统提示词 | 保留 | 外部另维护无机密公共版本 |

> 不要假设 SHA-256 架构 ID 自动满足匿名化要求；是否允许跨边界导出仍以公司安全审批为准。

---

## 2. 对接内部 Archai 的四点替换（适配层骨架）

不要拆改内部 Archai 原有的训练器、缓存和模型构建代码。在内部工程新建薄适配模块 `internal_archai_adapter.py`，只实现以下 **4 个桥接点**：

### 2.1 算子双向脱敏映射（兼顾合规与预训练偏置检验）

```python
INTERNAL_TO_PUBLIC_OP = {
    "company_custom_conv_k3_v2": "op_a",
    "company_custom_conv_k5_gated": "op_b",
    "company_fast_pointwise": "op_c",
}
PUBLIC_TO_INTERNAL_OP = {v: k for k, v in INTERNAL_TO_PUBLIC_OP.items()}
```

### 2.2 搜索空间三函数替换

将 [`search.py`](../../demos/agentic_nas_demo/search.py) 中的 `random_spec`、`random_action`、`apply_action` 映射到内部 `ArchaiSearchSpace`：

```python
class InternalArchaiSpacePort:
    def __init__(self, archai_space) -> None:
        self.space = archai_space

    def sample_initial(self, rng) -> tuple[str, dict]:
        model = self.space.random_sample(rng=rng)
        return model.archid, export_anonymous_spec(model.metadata)

    def apply_declarative_action(self, parent_model, action: dict):
        # 还原脱敏标识 -> 调用内部受控 block/cell/op 变异并执行 space.validate(child)
        child_model = build_validated_child(self.space, parent_model, action)
        return child_model.archid, export_anonymous_spec(child_model.metadata)

    def sample_native_mutation(self, parent_model, rng):
        # 供 llm_ratio 剩余配额与 fallback_to_native 直接调用原有启发式变异
        action_record, child_model = native_single_step_mutate(self.space, parent_model, rng)
        return action_record, child_model.archid, export_anonymous_spec(child_model.metadata)
```

### 2.3 真实评估指标方向与参考点校准（高频踩坑点）

[`pareto.py`](../../demos/agentic_nas_demo/pareto.py) 默认契约为 **`quality` 越大越好（Maximize），`params_m` 与 `latency_ms` 越小越好（Minimize）**。内网对接真实评估器时务必核对：

1. **指标方向统一**：若内部主指标为 **Validation Loss / Perplexity / Error Rate（越小越好）**，入账时统一做单调方向转换（如 `quality = -val_loss`），并同步传入负 `--ref-quality`（如 `--ref-quality -10.0`）。
2. **Hypervolume 参考点锁定**：跑完 `round_00` 初始种群后，将 `--ref-latency-ms` 设为**目标设备延迟硬上限的 `1.1 ~ 1.2` 倍**，并在同一实验的所有基线与随机种子间严格锁定同一参考点。
3. **真实设备测速去噪**：上板测速包含预热（Warmup ≥ 20 次）并取多次测量中位数（≥ 50 次），防止设备温度降频产生伪非支配解。

### 2.4 内网多模型（GLM / MiniMax / Claude）接入与实验定位

不要同时让两个大模型在单次提案内自由辩论，应把模型能力与混合演化机制分开验证：

- **主实验**：固定一个内网主力模型（如 Claude 或 GLM），比较 `llm_ratio = 0.0`（原生演化）、`stateless`、`memory` 与 `llm_ratio = 0.67`（混合演化）；
- **模型迁移实验**：保持同一提示词、同一初始种群与相同候选预算，将 `Agent B` 端点切换到另一内网模型（如 MiniMax），验证收益来自混合演化与几何空洞机制而非单一模型偏好。

批量实验可通过约 25 行标准库 HTTP 封装直接接入 [`run_search`](../../demos/agentic_nas_demo/search.py)：

```python
import hashlib
import json
import time
import urllib.request


def make_intranet_agent_b(endpoint: str, api_key: str, model_name: str, system_prompt: str):
    prompt_hash = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:12]

    def call_agent_b(obs: dict) -> tuple[dict, dict]:
        req_body = json.dumps(
            {
                "model": model_name,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(obs, ensure_ascii=False)},
                ],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=req_body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        )
        t0 = time.monotonic()
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        latency_ms = round((time.monotonic() - t0) * 1000, 2)
        content = json.loads(raw["choices"][0]["message"]["content"])
        usage = raw.get("usage", {})
        usage_meta = {
            "iteration": obs["iteration"],
            "role": "agent_b",
            "model": model_name,
            "prompt_tokens": int(usage.get("prompt_tokens", 0)),
            "completion_tokens": int(usage.get("completion_tokens", 0)),
            "latency_ms": latency_ms,
            "prompt_hash": prompt_hash,
        }
        return content, usage_meta

    return call_agent_b
```

---

## 3. 可直接复制给内网 Coding Agent 的《自动化移植任务书》

在内网打开 OpenCode / Codex / Claude Code，将内部 Archai 仓库与拷入的 `agentic_nas_demo` 参考包放在同一工作区，替换方括号路径后直接发送：

```text
请帮我将外部 clean-room 参考实现（agentic_nas_demo/search.py 与 pareto.py）移植对接到当前内部 Archai NAS 工程中。

【内部工程信息】
- 内部 Archai 搜索控制器路径：[填写 EvolutionParetoSearch 所在文件路径]
- 内部 SearchSpace 定义路径：[填写 SearchSpace 所在文件路径]
- 内部训练与目标设备测速入口：[填写 evaluator 或集群提交脚本路径]
- 运行输出与 Checkpoint 目录：[填写内部忽略目录，如 outputs/hybrid_archai]

【硬性工程约束】
1. 不得修改现有训练器、数据加载、模型算子实现或原有评估器逻辑；仅优化架构变量（NAS 单轨），严禁把学习率、batch_size、warmup、epochs 等训练超参加入可变动作空间。
2. 当设置 llm_ratio=0.0 时，搜索流程必须 100% 退化为内部原生演化行为，不影响原有回归测试。
3. Agent B 只能输出声明式 block/cell/op 变异 JSON，不得生成或执行任何模型源码。
4. 执行侧回填的 AgentAFacts 只能包含客观异常（OOM、发散、算子耗时热点）与 infra_flake_retries，保留处方字段拦截校验。
5. 对私有算子名实施双向脱敏映射，不把未审批源码或算子细节发往未授权端点。

【执行步骤】
第一步（只读勘察，先汇报再改代码）：
- 阅读上述内部路径，定位：1) 架构元数据与唯一哈希生成方式；2) 原生单步 mutate 实现；3) 目标指标名称与优化方向（最大化或最小化）；4) 延迟/显存单位与典型量级。
- 输出预计新增/修改的文件清单与 4 个适配函数签名，等待确认。

第二步（实现薄桥接层）：
- 新建 internal_archai_bridge.py，将 SteppableHybridSession 的初始采样、动作应用、原生变异回退对接到内部 SearchSpace，并校准 hypervolume_2d 的参考点（--ref-quality / --ref-latency-ms）与指标正负号方向。
- 保持 init / record / export-obs / commit-actions / status 五个单步 CLI 子命令契约不变。

第三步（单测与冒烟验收）：
- 编写单元测试覆盖：1) 合法与越界 block/cell/op 动作；2) 重复架构去重与 fallback_to_native 补位；3) 指标方向与二维 Hypervolume 单调性；4) CLI 完整单轮往返。
- 使用 mock evaluator 跑通 llm_ratio=0.0、0.67、1.0 三种模式的冒烟测试并汇报结果。
```

---

## 4. 内网上线前 8 项验收清单与常见排障

### 4.1 验收清单（全部打勾后再启动正式 GPU 搜索）

- [ ] **训练配方冻结核验**：所有候选共享完全一致的优化器、学习率调度、数据划分、训练样本/步数上限与随机种子策略。
- [ ] **指标方向核验**：手工构造高精度低延迟点与低精度高延迟点，验证 `pareto_frontier` 仅保留前者且 `hypervolume_2d` 严格增大。
- [ ] **参考点锁定**：已根据初始种群真实指标标定 `--ref-quality` 与 `--ref-latency-ms` 并写入实验 `PROTOCOL.md`。
- [ ] **原生退化一致性**：`llm_ratio = 0.0` 下连续跑 2 代，`invalid_actions == 0` 且正常更新前沿与 `results.tsv`。
- [ ] **回退槽位满载**：故意向 `commit-actions` 注入越界与重复动作，确认 `fallback_to_native` 自动补满当轮并发槽位。
- [ ] **运维抖动隔离**：填入 `infra_flake_retries: 1`，确认该架构未被标为 `failed` 且可正常重测。
- [ ] **双 Agent 权限锁死**：验证 `@pareto-architect` 子代理无法调用 `bash` 或修改仓库文件。
- [ ] **双成本账本落盘**：确认 `search_result.json` 中 `gpu_seconds_total`、`agent_a_tokens_total`、`agent_b_tokens_total` 独立入账。

### 4.2 常见移植故障速查

| 现象 | 根因定位 | 解决方式 |
| --- | --- | --- |
| `hypervolume_2d` 恒为 `0.0` | 真机延迟超过了默认 `ref_latency_ms=1.5` 或 `-val_loss` 低于默认 `ref_quality=0.0` | 在 `init` 时显式传入适配真实量纲的 `--ref-latency-ms` 与 `--ref-quality` |
| Pareto 前沿挑出了精度最差模型 | 内部指标是 `loss / perplexity`（越小越好），直接填入了按最大化计算的 `quality` 字段 | 入账前统一转为最大化标量（如 `-val_loss`） |
| 多轮后 `Agent B` 重复率明显升高 | `memory_mode` 被误设为 `"stateless"`，或提示词未要求避开 `memory.visited_arch_ids` | 开启 `memory_mode="memory"` 并保持 `llm_ratio=0.67` 让原生演化维持种群多样性 |
