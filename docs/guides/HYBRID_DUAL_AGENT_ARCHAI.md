# 基于 Archai 的轻量混合演化与双 Agent 挂载指南

本文说明如何在**不引入重型新框架、不重写现有 Archai 核心**的前提下，将 `EvolutionParetoSearch` 拆解为轻量单步 `Ask / Tell` 桥接接口（统一实现见 [`search.py`](../../demos/agentic_nas_demo/search.py) 与 [`__main__.py`](../../demos/agentic_nas_demo/__main__.py)），并挂载到 **OpenCode、Codex、Claude Code 或自研 Harness** 的双 Agent 协作闭环中。内网落地、安全脱敏边界与代码替换细节请配合阅读 [内网移植实操手册](INTRANET_PORTING_PLAYBOOK.md)。

---

## 1. 架构分工与单步状态机

### 1.1 三方边界

| 组件 | 角色定位 | 允许权限 | 严格禁止 |
| --- | --- | --- | --- |
| **`SteppableHybridSession` + Archai 内核** | 确定性状态机与数学真理源 | 架构合法性校验、`arch_id` 去重、原生 `mutate`、Pareto/Hypervolume 计算、原子落盘 | 不绑定任何特定 LLM SDK 或集群接口 |
| **Agent A（执行与数据官）** | 主会话 / 队列唤醒宿主 | 提交训练与真机测速作业、原地重试 `infra_flake`、只读提取客观日志事实、调用单步 CLI 存盘 | 禁改模型源码与冻结训练配方；禁止向观察包塞入主观修改建议 |
| **Agent B（候选架构策略官）** | 无工具只读 Subagent | 仅读取 `export-obs` 导出的 JSON 观察包，返回声明式 `MutationAction` JSON | 禁用 `bash`、`edit`、`write` 与任何外部集群调用 |

### 1.2 状态机流转

```text
  init ──► [awaiting_evaluations] ──(Agent A 调 record 回填指标与客观事实)──► [awaiting_proposals]
                 ▲                                                                   │
                 │                                                    (1) export-obs 导出观察包
                 │                                                    (2) 只读唤起 Agent B
                 └────(commit-actions 校验 + 原生演化混编/回退)──────────────────────┘
                                           │
                          (达到 max_iterations 且全部回填完毕)
                                           ▼
                                      [completed]
```

---

## 2. 标准数据契约字典（附样例文件）

所有跨进程交接均采用纯 JSON / TSV 文件，样例位于 [`demos/agentic_nas_demo/examples/`](../../demos/agentic_nas_demo/examples/)：

1. **待测候选批次 `round_XX_candidates.json`**（`init` 与 `commit-actions` 输出）
   - `iteration`（`int`）：当前世代号（`0` 为初始种群）。
   - `candidates`（`list`）：每项含 `arch_id`（规范化架构 SHA-256 前 12 位）与完整声明式 `architecture`。
2. **评测回执与客观事实** — 样例见 [`agent_a_record_payload.json`](../../demos/agentic_nas_demo/examples/agent_a_record_payload.json)
   - `--evaluations`：`{"evaluations": [{"arch_id", "quality_proxy", "params_m", "latency_proxy_ms"}], "failed": {"<arch_id>": "oom|nan_divergence|timeout"}}`。失败架构计入 `attempted_count` 搜索预算，但不进入 Pareto 前沿。
   - 回执须覆盖当前批次的每个候选，每个候选恰好出现一次。指标须为有限数值。事实和用量的 `iteration` 须与各自提交的轮次一致。
   - `--facts`（[`AgentAFacts`](../../demos/agentic_nas_demo/search.py)）：仅限客观描述字段 `oom_arch_ids`、`diverged_arch_ids`、`infra_flake_retries`（集群瞬时故障重试次数，独立记账不污染架构记忆）、`latency_hotspots` 与 `notes`。状态机会自动拦截 `actions / proposals / recommended_field` 等越界处方键。
   - `--agent-a-usage` / `--agent-b-usage`（[`LLMUsageRecord`](../../demos/agentic_nas_demo/search.py)）：记录 `iteration`、`role`（`agent_a` 或 `agent_b`）、`model`、`prompt_tokens`、`completion_tokens`、`latency_ms`、`prompt_hash`。
3. **混合演化观察包 `iteration_XX_observation.json`** — 样例见 [`hybrid_observation.json`](../../demos/agentic_nas_demo/examples/hybrid_observation.json)
   - 基础前沿：`pareto_frontier`、`remaining_budget`、`allowed_action_schema`。可选字段值位于 `allowed_action_schema.action.allowed_values`。
   - 配额说明：`requested_action_count`（归属 `Agent B` 的名额 `round(proposals * llm_ratio)`）与 `native_evolution_quota`（归属底层原生随机变异的名额）。
   - `evolution_signals`（始终包含）：当前 `hypervolume_2d` 与按最大潜在 `ΔHV` 矩形面积降序排列的前沿空洞 `frontier_crowding_gaps`。
   - `memory`（仅 `memory_mode="memory"` 包含，`stateless` 自动剥离）：已访问 `visited_arch_ids`、各 `(level, field)` 历史边际斜率表 `field_sensitivity`、最近 12 条父子差分 `recent_lineage` 与最近 3 轮 `agent_a_facts`。
4. **Agent B 动作输出 Schema** — 标准校验文件见 [`agent_b_actions.schema.json`](../../demos/agentic_nas_demo/examples/agent_b_actions.schema.json)
   - 严格要求 `{"actions": [{"parent_id", "level", "target_index", "field", "value"}]}`，禁止夹带额外字段、Markdown 代码块或 Python 代码。
5. **全局只读总表 `results.tsv` 与结果汇总 `search_result.json`**
   - 每轮 `record` 后原子刷新，直接包含 `source`（`initial | agent_b | native_evolution | native_fallback`）、客观指标、相对父代增量与双侧 Token/GPU 成本汇总。

---

## 3. 单轮四步 CLI 闭环

```bash
nas_cli() { PYTHONPATH=demos python3 -m agentic_nas_demo "$@"; }
RUN_DIR="demos/agentic_nas_demo/outputs/hybrid_run"

# 1. 初始化种群（产出 round_00_candidates.json）
nas_cli init --run-dir "$RUN_DIR" \
  --seed 7 --initial-population 6 --iterations 5 --proposals 6 --llm-ratio 0.67

# 2. Agent A 完成训练与真机测速后回填（原子写出 results.tsv 与 search_result.json）
nas_cli record --run-dir "$RUN_DIR" \
  --evaluations "$RUN_DIR/round_00_evals.json" \
  --facts '{"iteration": 0, "infra_flake_retries": 0, "latency_hotspots": {}}' \
  --gpu-seconds 120.5

# 3. 导出喂给 Agent B 的纯净观察包
nas_cli export-obs --run-dir "$RUN_DIR" --out "$RUN_DIR/obs_01.json"

# 4. 只读唤起 Agent B 拿到提案后，校验并与原生演化混编生成 round_01_candidates.json
nas_cli commit-actions --run-dir "$RUN_DIR" \
  --actions "$RUN_DIR/actions_01.json" \
  --agent-b-usage '{"iteration": 1, "role": "agent_b", "model": "internal-llm", "prompt_tokens": 850, "completion_tokens": 140}'
```

### 为提案加入模型上下文与先验知识

主会话从任务说明、知识库或历史结果中选取相关条目，按[示例 JSON](../../demos/agentic_nas_demo/examples/proposal_context.json)整理 `model_context` 和 `priors`。然后将导出的文件交给 Agent B：

```bash
nas_cli export-obs --run-dir "$RUN_DIR" \
  --proposal-context demos/agentic_nas_demo/examples/proposal_context.json \
  --out "$RUN_DIR/obs_01.json"
```

观察包保留当轮使用的先验，方便回查提案依据。Agent B 根据先验和搜索反馈选父架构与合法变异。动作校验、预算与原生演化仍由状态机负责。省略该参数即可导出原有观察包。需要由主会话检索资料并组织提案时，使用[共用启动提示词](NAS_BOOTSTRAP_PROMPT.md)。

---

## 4. 三类宿主的开箱挂载配置

### 4.1 OpenCode（`opencode.json` 双角色权限隔离模板）

在工程根目录放入以下配置，通过权限表在物理上禁止 `@pareto-architect` 接触文件写入与 Shell：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "agent": {
    "ops-steward": {
      "mode": "primary",
      "description": "Agent A：提交评估作业、提取客观日志事实并调用 agentic_nas_demo 存盘",
      "permission": {
        "edit": "deny",
        "write": "allow",
        "bash": "allow"
      }
    },
    "pareto-architect": {
      "mode": "subagent",
      "description": "Agent B：只读观察包，基于 Pareto 空洞与算子瓶颈生成声明式架构变异 JSON",
      "permission": {
        "edit": "deny",
        "write": "deny",
        "bash": "deny"
      }
    }
  }
}
```

### 4.2 Codex CLI（主会话 + `--sandbox read-only --output-schema` 子调用）

`Agent A` 在准备完 `obs_next.json` 后，可直接通过单步无副作用子进程调用 `Agent B`，利用 `--output-schema` 强制输出 100% 合规 JSON 并从 `--json` 事件流提取精确 Token 账本：

```bash
codex exec \
  --sandbox read-only \
  --output-schema demos/agentic_nas_demo/examples/agent_b_actions.schema.json \
  -o "$RUN_DIR/actions_next.json" \
  "请阅读 $RUN_DIR/obs_next.json，严格按 allowed_action_schema 与 requested_action_count 生成靶向 frontier_crowding_gaps 的声明式架构变异。"
```

### 4.3 Claude Code CLI 与其他 Agent 宿主

#### 让 Claude Code 主会话直接运行

在仓库根目录启动 `claude`，并使用已安装 PyTorch 的 Python 环境。让主会话运行下面的闭环即可，评估时沿用固定评估器和训练配方。

```text
在独立运行目录启动 AgenticNAS Ask/Tell。
运行 init 创建初始候选，然后执行固定评估器并调用 record 回填第 0 轮。
在 awaiting_proposals 阶段调用 export-obs，阅读观察包并生成规定数量的声明式变异，
通过 commit-actions 提交，再执行评估与 record。
按状态循环至 completed，输出候选数、提案来源和超体积轨迹。
使用 PYTHONPATH=demos python3 -m agentic_nas_demo；运行产物写入指定运行目录。
```

主会话可以交替承担 A 的执行职责和 B 的提案职责。需要非交互运行时，把同一任务说明交给 `claude -p`，并只授权该运行所需的评估器和 NAS CLI 命令。实时查看可将该运行目录传给[本地看板](../../demos/README.md)。[Claude Code 非交互模式](https://code.claude.com/docs/en/headless)

#### 只替换某个角色

替换哪个 Agent 就接哪一侧 JSON。执行宿主继续负责调用评估器和 NAS CLI。不同角色可以使用不同模型和宿主。

| 角色 | 上游输入 | Agent 返回 | 宿主提交 |
| --- | --- | --- | --- |
| A 的事实提取 | 本轮评估器的失败映射和重试次数 | 按失败类型归类的候选 ID 和重试次数 | `record --evaluations … --facts … --agent-a-usage …` |
| B 的架构策略 | `export-obs` 的观察包 | 符合动作 Schema 的 `{"actions":[…]}` | `commit-actions --actions … --agent-b-usage …` |

[Claude Code 桥接示例](../../demos/agentic_nas_demo/examples/claude_code_bridge.py)通过 `claude -p` 调用已配置的模型，读取 JSON 回包里的 `structured_output`，并生成 NAS 用量文件。两个调用都禁用工具，宿主直接执行冻结的评估器。A 的结果会与评估回执核对，数值指标始终来自评估器。用其他 Agent 时，保留这两对输入输出，替换 CLI 调用和用量字段映射即可。[Claude Code 非交互模式](https://code.claude.com/docs/en/headless)

在仓库根目录执行。示例演示第 0 轮回填和第 1 轮提案。运行目录已有初始化候选、评估器生成的 `round_00_evals.json`，以及宿主记录的重试次数。

```bash
nas_cli() { PYTHONPATH=demos python3 -m agentic_nas_demo "$@"; }
BRIDGE=demos/agentic_nas_demo/examples/claude_code_bridge.py
RUN_DIR=demos/agentic_nas_demo/outputs/claude-run
RETRIES=0  # 用本轮宿主实际记录的基础设施重试次数替换

# 第 0 轮评估结束后，给 A 最小的客观事实输入
jq --argjson retries "$RETRIES" \
  '{iteration: 0, failed: (.failed // {}), infra_flake_retries: $retries}' \
  "$RUN_DIR/round_00_evals.json" > "$RUN_DIR/a_input_00.json"
python3 "$BRIDGE" agent_a --input "$RUN_DIR/a_input_00.json" --out-dir "$RUN_DIR" &&
nas_cli record --run-dir "$RUN_DIR" --evaluations "$RUN_DIR/round_00_evals.json" \
  --facts "$RUN_DIR/agent_a_00_response.json" --agent-a-usage "$RUN_DIR/agent_a_00_usage.json" &&
nas_cli export-obs --run-dir "$RUN_DIR" --out "$RUN_DIR/obs_01.json" > /dev/null &&
python3 "$BRIDGE" agent_b --input "$RUN_DIR/obs_01.json" --out-dir "$RUN_DIR" &&
nas_cli commit-actions --run-dir "$RUN_DIR" --actions "$RUN_DIR/agent_b_01_response.json" \
  --agent-b-usage "$RUN_DIR/agent_b_01_usage.json"
```

随后评估 `round_01_candidates.json`，将 A 输入的 `iteration` 改为 1 并回填。生产宿主在 B 配额为零时直接提交空动作；网关调用失败时保留已有状态，可按运行配置重试，或显式提交空动作让原生演化补位。集群提交、轮询和原地重试仍由执行宿主负责。

### 4.4 长训练“事件唤醒”脚本模式（训练期 0 LLM Token 消耗）

当单轮真实训练耗时数十分钟至数小时时，不要让宿主对话挂起轮询，改用轻量外部队列循环按事件唤醒：

```bash
while true; do
  STATE=$(jq -r '.status' "$RUN_DIR/state.json")
  [[ "$STATE" == "completed" ]] && break

  if [[ "$STATE" == "awaiting_evaluations" ]]; then
    # 纯 Python/Shell 提交集群作业并阻塞等待硬件回执（此阶段 0 LLM 开销）
    ./internal_scripts/run_and_wait_cluster_batch.sh "$RUN_DIR"
    # 唤醒 Agent A 做一次日志降噪与 record 存盘
    codex exec "读取最新集群日志回执，提取客观 AgentAFacts 并调用 agentic_nas_demo record 存盘：$RUN_DIR"
  elif [[ "$STATE" == "awaiting_proposals" ]]; then
    PYTHONPATH=demos python3 -m agentic_nas_demo export-obs --run-dir "$RUN_DIR" --out "$RUN_DIR/obs_next.json"
    codex exec --sandbox read-only \
      --output-schema demos/agentic_nas_demo/examples/agent_b_actions.schema.json \
      -o "$RUN_DIR/actions_next.json" \
      "根据 $RUN_DIR/obs_next.json 生成候选架构动作。"
    PYTHONPATH=demos python3 -m agentic_nas_demo commit-actions \
      --run-dir "$RUN_DIR" --actions "$RUN_DIR/actions_next.json"
  fi
done
```

---

## 5. 双 Agent 标准系统提示词模板

### 5.1 Agent A（实验执行与数据官）

```text
你是实验执行与数据管家（Agent A）。训练配方、数据划分与评估器已严格冻结，你不得修改任何模型或训练源码。
每轮职责：
1. 读取当前轮 round_XX_candidates.json，提交训练与目标设备真实延迟/显存评测任务。
2. 若遇节点掉线、挂载超时等瞬时基础设施故障，原地重提并累加 infra_flake_retries，切勿记为模型失败。
3. 从报错日志与硬件 Profile 中仅提取客观描述性事实（oom_arch_ids、diverged_arch_ids、latency_hotspots），严禁提出任何架构修改建议（含 actions/proposals/recommended_field 将被状态机拒绝）。
4. 调用 agentic_nas_demo record 原子存盘；若进入 awaiting_proposals，导出观察包交由只读子代理 @pareto-architect 生成动作并执行 commit-actions。
```

### 5.2 Agent B（候选架构策略官 `@pareto-architect`）

```text
你是混合演化多目标神经架构搜索策略器（Agent B）。
输入包含当前 pareto_frontier、evolution_signals.frontier_crowding_gaps（按最大潜在 ΔHV 面积排序的前沿空洞）以及可选的历史字段边际斜率 field_sensitivity 与客观硬件瓶颈事实 agent_a_facts。

规则：
1. 严格返回满足 Schema 的 {"actions": [...]} JSON，数组长度必须等于 requested_action_count（剩余 native_evolution_quota 名额由底层原生演化自动补齐）。
2. parent_id 必须取自 pareto_frontier，每次动作仅修改单一合法字段（block/cell/op），且避免碰撞 memory.visited_arch_ids。
3. 不得生成 Python 代码、新算子名称或任何训练超参数（如 lr、batch_size、epochs）。
4. 策略优先级：
   - 围绕 hv_pocket_area 最大的空洞两侧父代（left_arch_id / right_arch_id）做定向扩缩，填补前沿断档；
   - 若某父代存在 latency_hotspots，定向缩小对应层的卷积核或扩展比；
   - 结合 field_sensitivity 优先选择正质量增益、低延迟代价的层级字段。
```
