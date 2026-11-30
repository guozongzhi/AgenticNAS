---
title: "Amortizing Scaling Law Construction Costs"
authors: "Abhash Kumar Jha, Diana Alexandra Onuţu, Neeratyoy Mallik, Swagatam Haldar, Sam Laing, Niccolò Ajroldi, Shiwei Liu, Joaquin Vanschoren, Aaron Klein"
year: "2026"
venue: "NeurIPS 2026 AXIOM Workshop; arXiv:2609.05016v2"
paper_url: "https://arxiv.org/abs/2609.05016"
source_pdf: "https://arxiv.org/pdf/2609.05016"
parser: "Codex"
parsed_on: "2026-11-30"
status: codex_draft
tags: [mixed-search-space, hpo, bayesian-optimization, scaling-law, multi-fidelity, compute-budget]
---

# Amortizing Scaling Law Construction Costs

> 本笔记基于 18 页 arXiv v2/NeurIPS AXIOM Workshop PDF 与作者公开仓库。所有结果均为作者报告；仓库尚未复现。

## 一句话结论

- 论文把 scaling-law 数据收集改写为 cost-aware BO：按 compute window 逐步扩大可选配置，并用 surrogate fantasies 补齐未训练网格；作者在已有 benchmark grids 上回放，报告可用完整网格 1%–10% 的 FLOPs 恢复近似 scaling-law fit（PDF pp.1–5、9–18）。
- 搜索同时改变 model parameter count `N`、token budget `D` 与 learning rate/batch size 等训练超参，部分数据集还有 architecture/warmstart 字段，因此必须归 `mixed-search-space`；它不能作为 fixed-architecture HPO 或 architecture-only NAS 的直接效果证据（PDF pp.3、9–13）。

## 搜索对象、固定变量与算法

- 目标不是返回一个单点最佳配置，而是以最小累计 compute 恢复跨尺度 best-loss envelope 与 `L(C)` / `L(N,D)` 的 scaling-law parameters。候选为离散历史 grid 中的 `(N,D,lambda)`；`lambda` 包括 learning rate、batch size、Adam beta2 等（PDF pp.2–4、9–13）。
- BO surrogate 与 acquisition 在已观测配置上更新；`Window` 只允许当前 compute ceiling 内的候选，随后扩大窗口。fantasization 用 surrogate 预测 wider grid，以便拟合参数而不执行全部训练（PDF pp.3–4、10–11, Fig. 3）。
- 数据、已有候选网格和 loss evaluator 在离线 replay 中固定；没有 LLM/Agent、reflection 或 language memory。停止由累计 FLOPs budget 决定。

## 预算、公平性与作者结果

- 主对照在同一 OELLM-English grid、同一 GP/LCB BO 下比较 `Full` 与 `Window`，并分别启用/禁用 fantasies；每条曲线 10 seeds，以累计 FLOPs 为预算轴（PDF pp.3–4、14, Fig. 2, Table 5）。
- 作者报告 Window+fantasization 相比 Full variants 约 10–100× 更早恢复系数；在完整 grid 1% compute 时，外推 6–7 个数量级的 predicted losses 与 full-data fit 相差不超过 1.6%（PDF pp.4–5, Table 1）。
- 附录把 Window 应用于 random search 与其他 surrogate/acquisition/datasets，并报告 10-seed bands；但所有训练 loss 已来自既有 grids，节省量是离线 counterfactual 的 FLOPs 选择成本，不是本轮实际重新训练得到的 GPU-hours/墙钟实测（PDF pp.12–18, Figs. 4–9）。

## 失败、成本与证据缺口

- primary budget 是估算/记录的 training FLOPs，近似 `C≈6ND`；未报告实际 GPU-hours、wall-time、peak memory、energy、failed/OOM/divergent runs 或 configuration retry/duplicate ledger。
- 各公开 grid 的 coverage 与字段不同：OELLM-English 51/54 `(N,D)` combinations，Porian-HP 只有 14% `(N,D)` coverage，Warmstart 还含 small-model size、warmstart method/parameters 和 hidden-size ratio。跨数据集结论受既有 grid 设计和离线 loss availability 限制（PDF pp.10–13, Tables 3–4）。
- fantasies 不是实测 loss；论文用 held-out grid 评价拟合，但没有证明策略在动态训练噪声、失败或真实队列/硬件成本下保持同样节省率。
- 作者代码仓库 `OpenEuroLLM/amortizing-scaling-law-fitting-costs` 可访问，本轮 HEAD 为 `989bb4b698a0b4a1554d95cda4527d3fa2a26c32`；尚未运行。

## 对本仓库的价值与边界

- 可迁移的是 compute-ordered candidate window、累计成本曲线、coefficient regret/held-out MSE/envelope recovery 等预算指标；不能把模型规模、token fidelity 与 recipe HPO 合并进仓库当前独立 NAS/HPO tracks。
- 若用于本仓库，只能作为未来工作：先在固定 Conv1d architecture 的 HPO track 上只改变 recipe，并以实际 attempted trials、GPU-hours、wall-time 与失败率评估 Window；architecture-only NAS 另行固定 recipe，不共享 archive/reward。

## 核验记录

- 官方 PDF：18 页、1,651,075 bytes、SHA-256 `d1c5c83315a666efbe66b102cc42a0d3095659b20d708c80317410fe77360b65`；HTTP 200、EOF、页数与逐页文本解析通过。
- 核对 PDF pp.1–18，重点为 Figs. 2–9、Tables 1–5 与 Appendix B–D。
