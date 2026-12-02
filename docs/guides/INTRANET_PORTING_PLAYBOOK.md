# 内网移植实操手册（Clean-Room → 内部 Archai 与私有模型端点）

本手册面向离线/受限内网环境，提供从本仓库参考实现向**公司内部 Archai `EvolutionParetoSearch`、真实训练/硬件测速管线及内网 OpenCode / Codex / 自研 Harness** 移植的分步清单、适配层代码骨架、易错点排障以及可直接粘贴给内网 Coding Agent 执行的任务书。

> **安全红线**：移植过程严格单向（外部 clean-room 参考 → 内网工程）。切勿将内部模型源码、真实私有算子名、业务数据集名称或内网实验原始轨迹逆向导出到外部仓库。

---

## 1. 离线搬运最小文件清单

将以下零第三方依赖参考文件拷入内网工作目录即可先在本地跑通控制流验证（注：若调度机仅跑桥接状态机、训练分发到远端 GPU 节点，[`hybrid_bridge.py`](../../demos/agentic_nas_demo/hybrid_bridge.py) 除默认演示 `evaluate` 外**仅依赖 Python 3.10+ 标准库**）：

| 外部参考文件 | 内网用途 | 是否需要修改 |
| --- | --- | --- |
| [`demos/agentic_nas_demo/pareto.py`](../../demos/agentic_nas_demo/pareto.py) | Pareto 支配排序、`hypervolume_2d`、`frontier_crowding_gaps` | 仅需按内部真实目标调整参考点 `ref_latency_ms` 与方向归一化 |
| [`demos/agentic_nas_demo/hybrid_bridge.py`](../../demos/agentic_nas_demo/hybrid_bridge.py) | 单步 `Ask/Tell` 状态机、`llm_ratio` 混合器、双账本与 `results.tsv` | 将搜索空间 3 个钩子替换为内部 `ArchaiSearchSpace` 适配器 |
| [`demos/agentic_nas_demo/examples/agent_b_actions.schema.json`](../../demos/agentic_nas_demo/examples/agent_b_actions.schema.json) | 限制 `Agent B` 结构化 JSON 输出的 Schema | 将 `field` 枚举替换为内部允许暴露的脱敏字段名 |
| [`demos/agentic_nas_demo/tests/test_hybrid_bridge.py`](../../demos/agentic_nas_demo/tests/test_hybrid_bridge.py) | 状态机、回退补位、防越权与双账本契约测试 | 保留并补充内部搜索空间边界单测 |

---

## 2. 对接内部 Archai 的四点替换（适配层骨架）

不要拆改内部 Archai 原有的训练器、缓存和模型构建代码。在内部工程新建一个薄适配模块 `internal_hybrid_adapter.py`，只实现以下 **4 个桥接点**：

### 2.1 算子双向脱敏映射（兼顾内网合规与预训练偏置检验）

若内网 LLM 端点只允许接收脱敏标识（或实验需检验 Agent 是否依赖算子先验名称），在导出观察包与解析动作之间加一层双向字典，内部 `ArchaiSearchSpace` 完全无感：

```python
# 内部真实算子 <-> Agent 可见标识（双向一一映射）
INTERNAL_TO_PUBLIC_OP = {
    "company_custom_conv_k3_v2": "op_a",
    "company_custom_conv_k5_gated": "op_b",
    "company_fast_pointwise": "op_c",
}
PUBLIC_TO_INTERNAL_OP = {v: k for k, v in INTERNAL_TO_PUBLIC_OP.items()}
```

### 2.2 搜索空间三函数替换

将 [`hybrid_bridge.py`](../../demos/agentic_nas_demo/hybrid_bridge.py) 中的 `random_spec`、`random_action`、`apply_action` 映射到内部 `ArchaiSearchSpace`：

```python
class InternalArchaiSpacePort:
    def __init__(self, archai_space) -> None:
        self.space = archai_space

    def sample_initial(self, rng) -> tuple[str, dict]:
        model = self.space.random_sample(rng=rng)
        anon_spec = export_anonymous_spec(model.metadata)
        return model.archid, anon_spec

    def apply_declarative_action(self, parent_model, action: dict):
        # 1. 将脱敏值还原为内部算子/参数
        # 2. 调用内部受控 block/cell/op 变异构造子模型并执行 space.validate(child)
        # 3. 严禁 eval/exec 任何代码字符串
        child_model = build_validated_child(self.space, parent_model, action)
        return child_model.archid, export_anonymous_spec(child_model.metadata)

    def sample_native_mutation(self, parent_model, rng):
        # 供 llm_ratio 剩余配额与 fallback_to_native 直接调用原有启发式变异
        action_record, child_model = native_single_step_mutate(self.space, parent_model, rng)
        return action_record, child_model.archid, export_anonymous_spec(child_model.metadata)
```

### 2.3 真实评估指标方向与参考点校准（高频踩坑点！）

[`pareto.py`](../../demos/agentic_nas_demo/pareto.py) 默认契约为 **`quality` 越大越好（Maximize），`params_m` 与 `latency_ms` 越小越好（Minimize）**。内网对接真实评估器时务必核对以下三项：

1. **指标方向统一**：
   - 若内部主指标为 **Validation Loss / Perplexity / Error Rate（越小越好）**，入账时必须做单调方向转换（例如存 `quality = -val_loss` 或 `1.0 / (1.0 + val_loss)`，并在字段说明中注明），否则 Pareto 非支配方向会完全反转！
2. **Hypervolume 参考点（`ref_quality`, `ref_latency_ms`）标定**：
   - 不要沿用 Demo 默认的 `ref_latency_ms = 1.5`！
   - **标定公式**：跑完 `round_00` 初始种群后，将 `ref_latency_ms` 设为 **目标设备延迟硬上限的 `1.1 ~ 1.2` 倍**（例如端侧 SLA 上限 `20 ms`，则固定 `ref_latency_ms = 24.0`），`ref_quality` 设为略低于最差可接受基线的常数，并在整个 3-Seed 实验的所有基线间**严格锁死同一参考点**（参考点不同会导致跨实验 Hypervolume 数值不可比）。
3. **真实设备延迟去噪**：
   - 上板测速必须包含预热（Warmup ≥ 20 次）并取多次测量中位数/P50（≥ 50 次），防止设备降频抖动产生伪非支配解。

### 2.4 内网模型 API 封装（供批量实验模式使用）

除交互式使用 OpenCode / Codex 外，若需在后台一键连跑 3 个随机种子的消融实验，只需给 [`run_hybrid_search`](../../demos/agentic_nas_demo/hybrid_bridge.py) 传入一个约 25 行的内网 HTTP 客户端函数：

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

在内网机器打开 OpenCode / Codex / Claude Code，将内部 Archai 仓库与拷入的参考文件放在同一工作区，替换下方方括号占位符后直接发送：

```text
请帮我将外部 clean-room 参考实现（hybrid_bridge.py / pareto.py）移植对接到当前内部 Archai NAS 工程中。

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

【执行步骤】
第一步（只读勘察，先汇报再改代码）：
- 阅读上述内部路径，定位：1) 架构元数据与唯一哈希生成方式；2) 原生单步 mutate 实现；3) 目标指标名称与优化方向（确认最大化还是最小化）；4) 延迟/显存单位与典型量级。
- 输出预计新增/修改的文件清单与 4 个适配函数签名，等待确认。

第二步（实现薄桥接层）：
- 新建 internal_hybrid_bridge.py，将 SteppableHybridSession 的初始采样、动作应用、原生变异回退对接到内部 SearchSpace，并校准 hypervolume_2d 的参考点与指标正负号方向。
- 保持 init / record / export-obs / commit-actions 四个 CLI 子命令契约不变。

第三步（单测与冒烟验收）：
- 编写单元测试覆盖：1) 合法与越界 block/cell/op 动作；2) 重复架构去重与 fallback_to_native 补位；3) 指标方向与二维 Hypervolume 单调性；4) CLI 完整单轮往返。
- 使用 mock evaluator 跑通 llm_ratio=0.0、0.67、1.0 三种模式的冒烟测试并汇报结果。
```

---

## 4. 内网上线前 8 项验收清单与常见排障

### 4.1 验收清单（全部打勾后再启动正式 GPU 搜索）

- [ ] **训练配方冻结核验**：确认所有候选共享完全一致的优化器、学习率调度、数据划分、训练步数/样本上限与随机种子策略。
- [ ] **指标方向核验**：手工构造一个高精度低延迟点与一个低精度高延迟点，验证 `pareto_frontier` 仅保留前者且 `hypervolume_2d` 严格增大。
- [ ] **参考点锁定**：已根据初始种群真实延迟上限标定 `ref_latency_ms` 并写入实验 `PROTOCOL.md`。
- [ ] **原生退化一致性**：`llm_ratio = 0.0` 下连续跑 2 代，`invalid_actions == 0` 且能正常更新前沿与 `results.tsv`。
- [ ] **回退槽位满载**：故意向 `commit-actions` 注入 1 条越界动作与 1 条重复动作，确认 `fallback_to_native` 自动补满当轮并发数，GPU 队列不空槽。
- [ ] **运维抖动隔离**：模拟 1 次瞬时集群重连并填入 `infra_flake_retries: 1`，确认该架构未被标为 `failed` 且可正常重测。
- [ ] **双 Agent 权限锁死**：在宿主中验证 `@pareto-architect` 子代理无法调用 `bash` 或修改任何仓库文件。
- [ ] **双成本账本落盘**：确认 `search_result.json` 中 `gpu_seconds_total`、`agent_a_tokens_total`、`agent_b_tokens_total` 均大于 0 且分开统计。

### 4.2 常见移植故障速查

| 现象 | 根因定位 | 解决方式 |
| --- | --- | --- |
| `hypervolume_2d` 恒为 `0.0` | 真实延迟超过了默认 `ref_latency_ms=1.5`（例如真机延迟为 `15 ms`），导致全部点被判在参考点外 | 在 `init` 时传入高于硬件 SLA 上限的 `ref_latency_ms`（如 `25.0`） |
| Pareto 前沿挑出了精度最差模型 | 内部指标是 `loss / perplexity`（越小越好），直接塞进了按最大化计算的 `quality` 字段 | 入账前统一转为最大化标量（如 `-val_loss`） |
| Linux CLI 报 `OSError: [Errno 36] File name too long` | 命令行内联传入了超长 JSON 字符串且旧脚本直接对其调了 `Path(s).is_file()` | 将大 JSON 落盘传文件路径，或使用最新版 [`_load_json_arg`](../../demos/agentic_nas_demo/hybrid_bridge.py) |
| 多轮后 `Agent B` 重复率明显升高 | `memory_mode` 被误设为 `"stateless"`，或提示词未要求避开 `memory.visited_arch_ids` | 开启 `memory_mode="memory"` 并保持 `llm_ratio=0.67` 让原生演化维持种群多样性 |
