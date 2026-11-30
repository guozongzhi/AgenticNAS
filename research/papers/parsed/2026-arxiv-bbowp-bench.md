---
title: "BBOWP-Bench: Evaluating LLMs on Black-Box Optimization Word Problems"
authors: "Yutaro Yamada, Kei Hiroshima, Nozomu Yoshinari, Kento Uchida, Shinichi Shirakawa"
year: "2026"
venue: "arXiv:2608.02612v2"
paper_url: "https://arxiv.org/abs/2608.02612"
source_pdf: "https://arxiv.org/pdf/2608.02612"
parser: "Codex"
parsed_on: "2026-11-30"
status: codex_draft
tags: [agentic-bo, benchmark, search-space-design, optimizer-selection, action-validity, budget-awareness]
---

# BBOWP-Bench：让 LLM 同时设计黑箱搜索空间与优化器

> 本笔记基于 49 页 arXiv v2 PDF 与作者公开仓库。它是通用 BBO 邻接基准，不是 NAS 或 fixed-architecture HPO 论文。

## 一句话结论

- BBOWP-Bench 给 LLM 自然语言任务、可用 optimizers 和 evaluation budget，要求一次性输出 search-space JSON 与 optimizer；再通过真实 BBO runs 评价 formulation。23 个任务来自 YAHPO Gym、Olympus、MECHBench、MuJoCo（PDF pp.1–7）。
- 该基准直接暴露 variable omission、invalid range、no-valid-evaluation 和 budget-aware optimizer selection，适合借鉴 action-validity/failure metrics；但它不固定神经架构，LLM 也不在 objective feedback 上迭代 proposal，因此不能当作 LLM-HPO 或 memory-aware NAS 效果证据（PDF pp.3–10）。

## 搜索对象、固定变量与 Agent 形态

- LLM 输出 `(search space S, optimizer a)`：变量集合、类型、范围/choices 可以变化，optimizer 从 CMA-ES、GP、SMAC3、TPE 等预定义集合选择。固定的是每个 task 的 executable canonical objective 与 adapter；生成空间中的变量映射回 canonical domain 后评价（PDF pp.3–6）。
- 评测包含 Easy/Medium/Hard 三种描述信息量，以及 Small `Nmax=100` 与 Large `Nmax=10,000` 两档 function-evaluation budget。比较 Gemini 3 Flash、Gemini 3.1 Pro、GPT-5 mini、GPT-5.2（PDF pp.6–7、15）。
- LLM 只做 formulation，没有 observation→proposal→evaluation→reflection 的多轮闭环，也没有跨 trial memory；BBO optimizer 后续运行不等于 LLM Agent 自己迭代。

## 协议、失败与作者结果

- Small 在全部 23 tasks 运行，Large 排除每次 evaluation 需一分钟以上的两个 MECHBench tasks；表格给出 3 optimization runs 的 mean/std。FRS 在 22 tasks 上用三 seeds 汇总，Gemini 3 Flash 0.617、GPT-5.2 0.596（PDF pp.6–8, Tables 2–3）。
- GPT-5.2 选择 GP/SMAC3/TPE 的比例从 Small 的 56.5% 降到 Large 的 30.4%；Gemini 3.1 Pro 从 78.3% 降到 30.4%，显示 optimizer choice 对 evaluation budget 有响应（PDF p.7）。
- Hard descriptions 下，Olympus/MECHBench 更常出现 invalid/ineffective spaces；案例中某范围没有可行值产生 `infinity`，另一个命名歧义导致 no valid evaluations。论文还用 100,000 uniform samples 和 2×2 space/optimizer replacement ablation 分离 search-space 与 algorithm 的影响（PDF pp.7–10）。

## 成本、公平性与缺口

- Small 大多数单次 run 少于一分钟，但两个 MECHBench settings 约 3 小时；Large 非 GP/SMAC3 约 3 小时，部分 GP/SMAC3 超过 48 小时并被终止（PDF p.15）。这些终止属于 optimizer runtime，不是 LLM invalid/retry ledger。
- 论文未报告 LLM calls/tokens/费用、prompt sampling seed/temperature、端到端生成 wall-time，也没有按 attempted LLM outputs 统计 JSON parse failure、retry 或 duplicate formulation。
- human reference 使用 Easy description，可能给 reference formulation 更多信息；任务仅 23 个，条件搜索空间不受支持，且 FRS reference sampling 本身受预定义 canonical adapter 限制（PDF pp.6、10、14）。
- 作者仓库 `shiralab/bbowp-bench` 可访问，本轮 HEAD 为 `cc1ef290fb27323eec9900c3e8d9c531420ce4a1`；尚未运行。

## 对本仓库的价值与边界

- 可迁移：把 action validity 拆成 schema-valid、variable-complete、range-feasible、optimizer-compatible、objective-evaluated；把 invalid/no-valid-evaluation 计入 attempted budget，并做 space-only/proposer-only 2×2 消融。
- 不可迁移：开放式变量选择会混合 architecture、recipe、data 与 solver choice。AgenticNAS 当前应继续使用 typed architecture-only NAS 与 fixed-backbone HPO 两条独立轨，不共享 search space 或 reward。
- 最小复现实验是在固定 typed Conv1d architecture schema 下，比较 LLM 仅选 mutation policy 与固定 native/random/evolution policy；统一 100 attempted actions、valid unique candidates、GPU/LLM/墙钟 caps，并报告 invalid range、missing field、duplicate 与 evaluation failure。

## 核验记录

- 官方 PDF：49 页、1,335,286 bytes、SHA-256 `fcd089340066afcc21e070acab3aaa08715170a3d45d01e271f8c80fe4dd91e3`；HTTP 200、EOF、页数与逐页文本解析通过。
- 核对 PDF pp.1–15 及 appendices 中任务、prompt、硬件和执行时间说明；重点为 Tables 1–4、Figs. 1–2 与 Appendix B/K/M。
