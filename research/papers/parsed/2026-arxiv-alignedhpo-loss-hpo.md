---
title: "AlignedHPO: Efficient Surrogate-Guided Loss Hyperparameter Optimization"
authors: "Ivan Karpukhin, Andrey Savchenko"
year: "2026"
venue: "arXiv:2611.22658v1"
paper_url: "https://arxiv.org/abs/2611.22658"
source_pdf: "https://arxiv.org/pdf/2611.22658"
parser: "Codex"
parsed_on: "2026-11-30"
status: codex_draft
tags: [hpo, fixed-architecture, hypergradient, loss-hyperparameters, peak-memory]
---

# AlignedHPO：固定架构上的在线 loss 超参数优化

> 本笔记基于 10 页 arXiv v1 PDF。所有数字均为作者报告，仓库尚未复现。

## 一句话结论

- 这是传统 `fixed-architecture HPO`，不是 LLM/Agent 方法：ResNet-18、ResNet-50 或 MobileFaceNet backbone 固定，在线改变 Focal Loss 的 class weights/focusing parameters 或 ArcFace 的 scale/margin，以 validation surrogate 的梯度对齐更新超参数（PDF pp.2–7）。
- 它提供真实 hypergradient latency/peak-memory 对照和固定训练协议，但没有 attempted-trial、失败/重复、总 GPU-hours/墙钟账本；CIFAR 对照还因 implicit differentiation 内存更高而使用不同 batch size，不能当作严格等预算黑箱 HPO 排名（PDF pp.5–8）。

## 搜索对象、固定变量与闭环

- 搜索对象是可微 loss hyperparameters `w`：CIFAR long-tail 上每类 `alpha_c` 与 `gamma_c`（共 `2C` 个），open-set face recognition 上 ArcFace scale `s` 与 margin `m`。层数、宽度、算子、连接和 backbone 均不变，因此属于训练配方 HPO，不是 NAS（PDF pp.3、6–8）。
- 方法以训练梯度对超参数的 Jacobian-vector product 估计 local hypergradient；validation gradient 来自 ROC-AUC 的可微 surrogate。dot-product 与 cosine alignment 为两种更新目标，EMA 历史训练梯度用于降低随机批噪声（PDF pp.3–5）。
- 这是每个训练 step 内的在线闭环，不产生离散 proposal/archive，也没有 LLM reflection、memory 或自然语言反馈；停止点由预设训练 epochs 决定（PDF pp.3–8）。

## 协议、预算与作者结果

- 计算效率实验固定 ResNet-50、ArcFace、batch 32、1,000 个 class-specific margins、NVIDIA RTX 4060，并复用预先计算的 validation gradient。JVP 为 81.4 ms/1,703.1 MiB，reverse-over-reverse 为 162.3 ms/2,061.2 MiB，五步 Neumann implicit differentiation 为 974.4 ms/3,055.9 MiB（PDF p.5, Fig. 1）。
- CIFAR-10/100-LT 固定 ResNet-18、200 epochs、SGD momentum 0.9、initial LR 0.1；除 implicit differentiation 因显存限制用 batch 96 外，其余方法 batch 128。AlignedHPO best variants 相对 cross-entropy 分别提高 3.46 与 2.08 percentage points；表内无方差或独立训练 seed 数（PDF pp.6–7, Table 2）。
- toy experiment 报告 5 次独立运行；face recognition 固定 MobileFaceNet、CASIA-WebFace、18 epochs、SGD/Nesterov/weight decay/schedule。CFP-FP-targeted dot alignment 为 89.26%，高于 fixed ArcFace 87.34%，但 LFW/AgeDB 上原始 ArcFace 仍更好，显示 validation-distribution overfit（PDF pp.6、8, Fig. 2, Table 3）。

## 成本、公平性与缺口

- 报告的是单次 hypergradient computation 的 latency 与 incremental peak GPU memory，不是端到端 training/search wall-time；未报告 GPU-hours、energy、attempted/valid/failed/OOM/divergence/duplicate/retry。
- CIFAR 的 implicit baseline batch size 不同，且 Fig. 1 排除 shared validation-gradient cost；论文也明确 Table 1 的 complexity 不含标准训练和 validation-gradient computation（PDF pp.3、5–6）。
- 论文只在 toy 的 5 runs 给出 seed variance；主 CIFAR/face 表未给多 seed 方差。没有 random/TPE/CMA-ES/black-box HPO 的 attempted-budget 对照。
- GitHub exact-title/repository search 未找到作者代码；论文仅说明 ChatGPT 用于写作、相关工作、代码开发和 proofreading，不构成 LLM proposer 或 Agent 闭环（PDF p.9）。

## 局限与本仓库价值

- 作者承认 single-step approximation 忽略 long-horizon effects、依赖 validation-gradient 质量，并受 surrogate/evaluation mismatch 与跨 validation distribution 泛化限制（PDF p.8）。
- 可作为 fixed-backbone HPO 的 gradient-based baseline，并提供单步 latency/peak-memory 测量模板；不能支撑 LLM-HPO policy 效果，也不能与 NAS 结果互换。
- 对本仓库的最小对照应固定同一 Conv1d Transformer 与数据 split，把 loss parameters 单列为 HPO space；与 random/TPE/CMA-ES/LLM-hybrid 在相同 attempted trials、GPU/墙钟 cap 下比较，同时把在线 JVP 的额外 memory/step-time 计入总成本。

## 核验记录

- 官方 PDF：10 页、427,719 bytes、SHA-256 `c5d1e779dbae694b79377b6f72d5ffa07f8b6bf76d074a22922e3dedae6f2694`；HTTP 200、EOF、页数与逐页文本解析通过。
- 核对 PDF pp.1–9，重点为 Fig. 1、Tables 1–3、Secs. 3–5。
