# 可运行 Demo

`demos/` 保存独立、可运行的 clean-room 示例。每个 Demo 在自己的子目录中集中维护实现、输入契约样例、测试和已忽略的运行输出。

当前目录：

- `agentic_nas_demo/`：4–10 层 Conv1d Transformer、block/cell/op 搜索空间、Pareto 空洞/超体积计算，以及统一支持整轮基线与单步双 Agent `Ask/Tell` 闭环的混合演化搜索器。
- `llm_paper_analysis/`：从本地 PDF 检索证据片段，供 Codex 直接生成结构化论文笔记。

从仓库根目录运行：

```bash
PYTHONPATH=demos python3 -m unittest discover -s demos/agentic_nas_demo/tests -v
PYTHONPATH=demos python3 -m agentic_nas_demo --iterations 3
PYTHONPATH=demos python3 -m agentic_nas_demo --heuristic-agent --iterations 3 \
  --trace-dir demos/agentic_nas_demo/outputs/hybrid-demo
PYTHONPATH=demos python3 -m agentic_nas_demo init --help
PYTHONPATH=demos/llm_paper_analysis python3 -m unittest discover \
  -s demos/llm_paper_analysis/tests -v
```

默认 trace 写入 `demos/agentic_nas_demo/outputs/demo/`；双 Agent 混合演化 JSON 契约样例位于 `demos/agentic_nas_demo/examples/`。

`--heuristic-agent` 让本地启发式策略和原生演化各承担一半提案名额。运行使用代理评估，`results.tsv` 记录候选来源和相对父代的指标变化，`search_result.json` 记录尝试数、驳回数和超体积轨迹。

用本地只读看板回放运行目录。在仓库根目录执行，端口默认是 8765。

```bash
PYTHONPATH=demos python3 -m agentic_nas_demo.dashboard --run-dir /path/to/run
```

可用 `--baseline-dir /path/to/native-run` 加入同种子、同预算的原生对照。运行中的页面会读取宿主写入的 `run_events.jsonl`，并继续显示最近一次成功读取的快照。见[看板设计](../docs/design/DUAL_AGENT_RUN_DASHBOARD.md)。
