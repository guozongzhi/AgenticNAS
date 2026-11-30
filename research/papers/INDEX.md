# 论文阅读索引

本索引把 `LLM × NAS` 与 `LLM × HPO` 分开维护。前者搜索神经网络结构并固定训练配方；后者搜索固定架构的训练超参数。当前不做联合搜索，完整约定见 [研究课题边界](../topics/README.md)。

<a id="llm-nas"></a>

## 课题一：LLM × NAS

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [Can AI Design a Better nnU-Net? A Hypothesis-Driven Architecture Discovery Loop from Failures to Design Rules](https://arxiv.org/abs/2611.32384) | 2026/arXiv | `llm-nas`, `hypothesis-driven`, `memory`, `failure-analysis`, `pareto` | [解析](parsed/2026-arxiv-hypothesis-driven-nnunet-nas.md) | 在 typed Conv1d 固定配方空间复现 principle-memory；匹配 attempted/valid/trained/GPU/LLM/墙钟预算并补代码、重复与运行失败账本 |
| codex_draft | [From Human Intent to In-Orbit Action: A Self-Learning Large Language Model Agent for 6G Satellite Networks](https://arxiv.org/abs/2610.34387) | 2026/arXiv | `llm-nas`, `graph-neuroevolution`, `memory`, `pareto` | [解析](parsed/2026-arxiv-almond-llm-nas.md) | 冻结 reward/recipe，只复现 structure-only proposals；补 candidate、LLM、GPU、真实 latency/memory/energy 完整账本 |
| codex_draft | [Neural Architecture Discovery via Autonomous Evolution](https://arxiv.org/abs/2507.18074) | 2026/COLM | `llm-nas`, `autonomous-research`, `memory`, `code-generation` | [解析](parsed/2026-colm-asi-arch.md) | 固化 typed architecture-only 子空间；补完整 reject/retry/trained ledger、LLM 成本、多 search seeds 与真实设备 Pareto |
| codex_draft | [EvoCast: Reliable Autonomous Research Agents for Iterative Forecasting Architecture Evolution](https://arxiv.org/abs/2610.04517) | 2026/arXiv | `llm-nas`, `time-series`, `memory`, `failure-ledger` | [解析](parsed/2026-arxiv-evocast.md) | 将开放代码编辑收敛为 typed Conv1d 动作；按 attempted/valid/trained/GPU/token/墙钟预算复核 stateless/memory-aware 对照 |
| codex_draft | [Agentic Discovery of Neural Architectures: AIRA-Compose and AIRA-Design](https://arxiv.org/abs/2605.15871) | 2026/arXiv v2 | `llm-nas`, `foundation-model`, `transformer`, `mamba`, `mixed-search-space` | [解析](parsed/2026-arxiv-aira-compose-design.md) | 锁定代码/manifest；分离 Compose 结构搜索与 Design 训练脚本优化，并补 attempted/duplicate/LLM/GPU/设备成本 |
| codex_draft | [AutoBCI: Forecast-Guided Agentic Neural Architecture Discovery for EEG-Based Brain--Computer Interfaces](https://arxiv.org/abs/2609.35456) | 2026/arXiv | `llm-nas`, `eeg`, `forecasting`, `code-generation` | [解析](parsed/2026-arxiv-autobci.md) | 等待代码/配置发布；按 attempted/eligible/trained 与 GPU/LLM 成本重建 stateless/memory-aware matched-budget 对照 |
| codex_draft | [Large Language Model-Guided Evolutionary Discovery of Native Neural Architectures for Spiking Sequence Modeling](https://arxiv.org/abs/2609.40258) | 2026/arXiv | `llm-nas`, `evolution`, `spiking`, `surrogate`, `novelty` | [解析](parsed/2026-arxiv-openarchevo.md) | 等待代码/架构程序；改用 validation-only fitness，并补 random/stateless/memory-aware 多 seed 等预算复核 |
| codex_draft | [EvoTreeNAD: Genealogy-Guided Evolution for LLM-Driven Neural Architecture Discovery](https://arxiv.org/abs/2609.29016) | 2026/arXiv | `llm-nas`, `evolution`, `genealogy`, `memory` | [解析](parsed/2026-arxiv-evotreenad.md) | 获取官方代码/trajectory；把开放式代码生成收敛到 typed Conv1d space，并与 random/native/stateless/memory-aware 做 matched-budget 多 seed 复核 |
| codex_draft | [Cognitive-YOLO: LLM-Driven Architecture Synthesis from First Principles of Data for Object Detection](https://arxiv.org/abs/2512.12281) | 2026/arXiv v2 | `llm-nas`, `architecture-synthesis`, `object-detection` | [解析](parsed/2026-arxiv-cognitive-yolo.md) | 补完整候选/失败/LLM/GPU 预算，并以 fixed-recipe random/evolution/stateless/memory-aware 对照复核 |
| codex_draft | [LEMUR 2: Unlocking Neural Network Diversity for AI](https://arxiv.org/abs/2607.06839) | 2026/arXiv | `llm-nas`, `benchmark`, `hardware-aware`, `real-device` | [解析](parsed/2026-arxiv-lemur2.md) | 审计公开数据库 provenance，筛出同任务同配方子集并复核 Android/Unity 测量协议 |
| codex_draft | [LLM-Driven Composite Neural Architecture Search for Multi-Source RL State Encoding](https://arxiv.org/abs/2512.06982) | 2025/NeurIPS LAW Workshop | `llm-nas`, `composite-architecture`, `transformer`, `reinforcement-learning` | [解析](parsed/2025-neuripsw-lacer-composite-nas.md) | 用同一 base LLM、相同 attempted/evaluated/GPU budget 复现 richer-feedback 消融，并公开 schema、失败记账与完整成本 |
| codex_draft | [Convergence Theory for Iterative LLM-Based Neural Architecture Search: A Parametric Cross-Entropy Framework with Closed-Form Proxy Reliability](https://arxiv.org/abs/2605.30103) | 2026/arXiv | `llm-nas`, `theory`, `proxy-fidelity`, `convergence` | [解析](parsed/2026-arxiv-convergence-theory-llm-nas.md) | 在单一任务和固定typed space内重算proxy SNR与finite-budget convergence；补multi-seed、完整manifest和可验证proof条件 |
| codex_draft | [AgenticRS-EnsNAS: Ensemble-Decoupled Self-Evolving Architecture Search](https://arxiv.org/abs/2603.20014) | 2026/arXiv | `llm-nas`, `theory`, `ensemble`, `acceptance-criterion` | [解析](parsed/2026-arxiv-agenticrs-ensnas.md) | 等待公开代码/benchmark；先修正Delta-E符号并用variance-aware置信gate做matched-budget复核 |
| codex_draft | [LM-Searcher: Cross-domain Neural Architecture Search with LLMs via Unified Numerical Encoding](https://aclanthology.org/2025.emnlp-main.478/) | 2025/EMNLP Main | `llm-nas`, `ranking`, `numerical-encoding`, `transformer`, `lora-rank` | [解析](parsed/2025-emnlp-lm-searcher.md) | 获取 paper-exact evaluators/manifests，以固定候选池和相同 evaluator 预算复现，并补 SFT/搜索 tokens、GPU-hours 与真实设备 latency |
| codex_draft | [Enhancing LLM-Based Neural Network Generation: Few-Shot Prompting and Efficient Validation for Automated Architecture Design](https://arxiv.org/abs/2512.24120) | 2025/arXiv v2 | `llm-nas`, `code-generation`, `few-shot`, `one-epoch-proxy` | [解析](parsed/2025-arxiv-few-shot-prompting-nas.md) | 冻结 paper commit，以相同 attempted/valid/trained 预算和多 search seeds 复核 n=1/3/6，并补 multi-epoch 排序与完整 GPU/LLM 成本 |
| codex_draft | [CoLLM-NAS: Collaborative Large Language Models for Efficient Knowledge-Guided Neural Architecture Search](https://arxiv.org/abs/2509.26037) | 2026/CVPR Workshops (CVPR-NAS Oral) | `llm-nas`, `multi-agent`, `weight-sharing`, `cell-search`, `transformer` | [解析](parsed/2026-cvprw-collm-nas.md) | 获取作者代码与完整 traces，统一 LLM/GPU/超网成本，并做 250-candidate matched-budget 多 seed 复现 |
| codex_draft | [AutoMCU: Feasibility-First MCU Neural Network Customization via LLM-based Multi-Agent Systems](https://arxiv.org/abs/2605.21560) | 2026/arXiv | `llm-nas`, `multi-agent`, `hardware-aware`, `mcu`, `deployment` | [解析](parsed/2026-arxiv-automcu.md) | 获取代码与 STM32Cube.AI/训练配置，补 latency/energy，并用 matched-budget HW-NAS 复现 |
| codex_draft | [ATHENA: Knowledge-guided agentic neural architecture search for AutoFormer-based electronic health record modeling](https://arxiv.org/abs/2608.21712) | 2026/arXiv | `llm-nas`, `transformer`, `knowledge-transfer`, `weight-sharing`, `multi-agent` | [解析](parsed/2026-arxiv-athena.md) | 锁定代码 commit，补齐 prior 构建与 LLM calls/tokens 成本，并做无 prior 的 matched-budget 复现 |
| codex_draft | [Consensus-gated Multi-Agent Neural Architecture Search for Seismic Fault Segmentation](https://arxiv.org/abs/2608.13889) | 2026/arXiv | `llm-nas`, `multi-agent`, `code-generation`, `test-feedback`, `parameter-budget` | [解析](parsed/2026-arxiv-consensus-gated-seismic-nas.md) | 改用独立 validation 反馈，增加单 LLM/随机/经典 NAS 与多 search-seed 对照 |
| codex_draft | [GraphIR: Architecture-Level Search States for LLM-Guided Neural Architecture Evolution](https://arxiv.org/abs/2608.01633) | 2026/arXiv | `llm-nas`, `architecture-ir`, `action-validity`, `code-evolution` | [解析](parsed/2026-arxiv-graphir.md) | 获取作者代码，复现 100-iteration matched-budget representation 消融 |
| codex_draft | [Agentic Neural Architecture Search](https://arxiv.org/abs/2607.07984) | 2026/arXiv | `llm-nas`, `slotted-architecture`, `evolution` | [解析](parsed/2026-arxiv-agentnas.md) | 复现 v1.0 tag，并核对 matched-budget 与 LLM 成本 |
| codex_draft | [Structuring Open-Ended NAS: Semi-Automated Design Knowledge Structuring with LLMs for Efficient Neural Architecture Search](https://arxiv.org/abs/2605.19247) | 2026/arXiv | `llm-nas`, `pareto`, `open-ended` | [解析](parsed/2026-arxiv-fairnad.md) | 核对知识库授权、LLM token 成本与公开代码 |
| codex_draft | [LLM-NAS: LLM-driven Hardware-Aware Neural Architecture Search](https://arxiv.org/abs/2510.01472) | 2026/GECCO | `llm-nas`, `pareto`, `hardware-aware` | [解析](parsed/2026-gecco-llm-nas.md) | 复算 HV/IGD，并核验预测器训练与真实设备外推 |
| codex_draft | [TacEvo: Self-Evolving Architecture Discovery for Robotic Tactile Perception via LLM-Driven Quality-Diversity Search](https://arxiv.org/abs/2606.30109) | 2026/arXiv | `llm-nas`, `quality-diversity`, `code-generation` | [解析](parsed/2026-arxiv-tacevo.md) | 核对高保真训练/硬件/LLM 成本，并做 matched-budget QD 消融 |
| codex_draft | [EvoPrompting: Language Models for Code-Level Neural Architecture Search](https://arxiv.org/abs/2302.14838) | 2023/arXiv | `llm-nas`, `evolution` | [解析](parsed/2023-neurips-evoprompting.md) · [PDF](pdfs/2302.14838-evoprompting.pdf) | 核对搜索预算与消融表格 |
| codex_draft | [LLMatic: Neural Architecture Search via Large Language Models and Quality Diversity Optimization](https://arxiv.org/abs/2306.01102) | 2024/GECCO | `llm-nas`, `evolution` | [解析](parsed/2024-gecco-llmatic.md) · [PDF](pdfs/2306.01102-llmatic.pdf) | 对比 QD archives 与 Pareto 前沿 |
| codex_draft | [NADER: Neural Architecture Design via Multi-Agent Collaboration](https://arxiv.org/abs/2412.19206) | 2024/arXiv | `llm-nas` | [解析](parsed/2024-arxiv-nader.md) · [PDF](pdfs/2412.19206-nader.pdf) | 将图动作映射到 block/cell/op |
| codex_draft | [SEKI: Self-Evolution and Knowledge Inspiration based Neural Architecture Search via Large Language Models](https://arxiv.org/abs/2502.20422) | 2025/arXiv | `llm-nas`, `memory`, `nas-bench-201` | [解析](parsed/2025-arxiv-seki.md) | 核对代码、随机种子、LLM 调用成本与完整预算 |
| codex_draft | [RZ-NAS: Enhancing LLM-guided Neural Architecture Search via Reflective Zero-Cost Strategy](https://proceedings.mlr.press/v267/ji25a.html) | 2025/ICML | `llm-nas`, `reflection`, `zero-cost`, `micro-macro` | [解析](parsed/2025-icml-rz-nas.md) | 复现公开代码，并统一候选、LLM 与最终训练预算 |
| codex_draft | [Resource-Efficient Iterative LLM-Based NAS with Feedback Memory](https://arxiv.org/abs/2603.12091) | 2026/arXiv | `llm-nas`, `memory`, `code-generation`, `single-gpu` | [解析](parsed/2026-arxiv-feedback-memory-nas.md) | 核对 proxy-to-full-training 转移、test-feedback 风险与多 search seeds |
| codex_draft | [Structured Progressive Knowledge Activation for LLM-Driven Neural Architecture Search](https://arxiv.org/abs/2605.04057) | 2026/ICML (paper claim) | `llm-nas`, `structured-editing`, `action-validity`, `clrs` | [解析](parsed/2026-icml-spark.md) | 复现五 seed 搜索并统一 attempts、LLM calls、GPU-hours 与最终训练预算 |
| codex_draft | [Delta-Based Neural Architecture Search: LLM Fine-Tuning via Code Diffs](https://arxiv.org/abs/2605.04903) | 2026/arXiv | `llm-nas`, `delta-editing`, `lora`, `single-epoch-proxy` | [解析](parsed/2026-arxiv-delta-nas.md) | 做单数据集 matched-corpus 消融，并用多 search seeds 与完整训练复核 |
| codex_draft | [LLM as a Tool, Not an Agent: Code-Mined Tree Transformations for Neural Architecture Search](https://arxiv.org/abs/2604.16555) | 2026/arXiv | `llm-nas`, `tree-search`, `module-mining`, `bayesian` | [解析](parsed/2026-arxiv-llmastool.md) | 获取作者代码，并统一候选、训练、GPU 与 LLM 成本复现 |
| codex_draft | [Data-Local Autonomous LLM-Guided Neural Architecture Search for Multiclass Multimodal Time-Series Classification](https://arxiv.org/abs/2603.15939) | 2026/arXiv | `llm-nas` | [解析](parsed/2026-arxiv-data-local-llm-nas.md) · [PDF](pdfs/2603.15939-data-local-llm-nas.pdf) | 核验两项数据集改进与退化结果 |
| codex_draft | [LLM-Guided Neural Architecture Search for Robust Co-Design of Physical Neural Networks](https://arxiv.org/abs/2606.10294) | 2026/arXiv | `llm-nas`, `pareto`, `hardware-aware` | [解析](parsed/2026-arxiv-uh-nas.md) · [PDF](pdfs/2606.10294-uh-nas.pdf) | 提取硬件目标与非理想性假设 |
| codex_draft | [MANAS: Multi-Agent Neural Architecture Search](https://arxiv.org/abs/1909.01051) | 2019/arXiv | `evolution` | [解析](parsed/2019-arxiv-manas.md) · [PDF](pdfs/1909.01051-manas.pdf) | 保留为非 LLM 多智能体基线 |

<a id="llm-hpo"></a>

## 课题二：LLM × HPO

这里的 HPO 是“LLM 辅助固定目标模型调参”，目标模型可以是 ViT、CNN、Encoder-Decoder 或 LM；层数、宽度、heads、算子和连接方式不属于本表的 HPO 搜索变量。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [BoLT: A Benchmark to Democratize Black-box Optimization Research for Expensive LLM Tasks](https://arxiv.org/abs/2605.17000) | 2026/arXiv v2 | `hpo`, `benchmark`, `bayesian-optimization`, `multi-fidelity` | [解析](parsed/2026-arxiv-bolt-llm-hpo-benchmark.md) | 只取 fixed-backbone HPO family；补真实 GPU-hours/失败账本，并与 Agent proposer 做 matched-budget 对照 |
| codex_draft | [FGSS-BO: Feedback-Guided Hypothesis Management for LLM-Based Bayesian Optimization](https://arxiv.org/abs/2610.21246) | 2026/arXiv | `hpo`, `fixed-architecture`, `llm`, `reflection`, `memory` | [解析](parsed/2026-arxiv-fgss-bo-hpo.md) | 在固定 Conv1d backbone 上复核结构化 hypothesis memory；匹配 objective evaluations、LLM tokens、墙钟与失败账本 |
| codex_draft | [GenomeHarness: Harnessing AI Agents for Reliable Adaptation of Genome Language Models](https://arxiv.org/abs/2608.21916) | 2026/arXiv | `hpo`, `fixed-architecture`, `mcts`, `agent-harness` | [解析](parsed/2026-arxiv-genomeharness.md) | 在同一 fixed backbone 上补 random/TPE/CMA-ES/pure-LLM matched-budget 与多 search-seed 对照 |
| codex_draft | [Using Large Language Models for Hyperparameter Optimization](https://arxiv.org/abs/2312.04528) | 2023/arXiv | `hpo` | [解析](parsed/2023-arxiv-llm-hpo.md) · [PDF](pdfs/2312.04528-llm-hpo.pdf) | 核对预算与 BO 对比 |
| codex_draft | [AgentHPO: Large Language Model Agent for Hyper-Parameter Optimization](https://arxiv.org/abs/2402.01881) | 2025/CPAL | `hpo` | [解析](parsed/2024-cpal-agenthpo.md) · [PDF](pdfs/2402.01881-agenthpo.pdf) | 人工复核 T5-Small Table 3 与 5/10-run 口径 |
| codex_draft | [Large Language Models to Enhance Bayesian Optimization](https://arxiv.org/abs/2402.03921) | 2024/ICLR | `hpo` | [解析](parsed/2024-iclr-llambo.md) · [PDF](pdfs/2402.03921-llambo.pdf) | 复用 LLM + BO 基线设计 |
| codex_draft | [Sequential Large Language Model-Based Hyper-parameter Optimization](https://arxiv.org/abs/2410.20302) | 2024/arXiv | `hpo`, `hybrid` | [解析](parsed/2024-arxiv-sllmbo.md) · [PDF](pdfs/2410.20302-sllmbo.pdf) | 人工复核单 seed 与 9/14 task 结论 |
| codex_draft | [AutoMMLab: Automatically Generating Deployable Models from Language Instructions for Computer Vision Tasks](https://arxiv.org/abs/2402.15351) | 2025/AAAI | `hpo`, `edge-vision`, `deployment` | [解析](parsed/2025-aaai-autommlab.md) · [PDF](pdfs/2402.15351-autommlab.pdf) | 复核 test-feedback 泄漏与不等轮次基线 |
| codex_draft | [Automated deep learning by recurrent hyperparameter optimization (Rocket)](https://doi.org/10.1038/s41467-026-72413-9) | 2026/Nature Communications | `hpo`, `tinyvit`, `rl` | [解析](parsed/2026-nature-rocket-hpo.md) · [PDF](pdfs/2026-nature-rocket-hpo.pdf) | 运行公开代码并核验 policy-training 摊销成本 |
| codex_draft | [Hyperparameter Optimization for Large Language Model Instruction-Tuning](https://arxiv.org/abs/2312.00949) | 2023/AAAI | `hpo`, `transformer` | [解析](parsed/2023-aaai-instruction-tuning-hpo.md) · [PDF](pdfs/2312.00949-llm-instruction-tuning-hpo.pdf) | 作为非 Agent HPO 基线 |

## 相邻方法：Mixed Search Space

这些论文同时改变结构与训练字段，不能直接支撑固定架构 HPO 或固定配方 NAS 的效果结论。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [Amortizing Scaling Law Construction Costs](https://arxiv.org/abs/2609.05016) | 2026/NeurIPS AXIOM Workshop, arXiv v2 | `mixed-search-space`, `hpo`, `bayesian-optimization`, `scaling-law`, `compute-budget` | [解析](parsed/2026-neuripsw-amortizing-scaling-law-costs.md) | 分离模型规模、token fidelity 与 recipe HPO；在 fixed architecture 上用实际 GPU/墙钟/失败账本复核 compute-window 策略 |
| codex_draft | [Hyperparameter and Neural Architecture Search via Evolutionary Optimization for Reinforcement Learning: HPNAS-RL](https://arxiv.org/abs/2610.36882) | 2026/arXiv | `mixed-search-space`, `nas`, `hpo`, `reinforcement-learning` | [解析](parsed/2026-arxiv-hpnas-rl-mixed.md) | 拆成 architecture-only 与 recipe-only 两轨，补 seeds、GPU-hours、失败/重复账本后再做 matched-budget joint 对照 |
| codex_draft | [Self-EvolveRec: Self-Evolving Recommender Systems with LLM-based Directional Feedback](https://arxiv.org/abs/2602.12612) | 2026/NeurIPS | `mle-agent`, `mixed-search-space`, `recommender`, `directional-feedback`, `memory` | [解析](parsed/2026-neurips-self-evolverec-directional-feedback.md) | 冻结 typed architecture-only 动作和 evaluator；保留 critique+probe+archive，并补 failed/invalid/duplicate/GPU/token 完整账本 |
| codex_draft | [BeFit: Shifting Complexity from Weights to Bernstein Activations for Resource-Constrained Sensing](https://arxiv.org/abs/2611.23520) | 2026/arXiv | `nas`, `mixed-search-space`, `hardware-aware`, `time-series`, `real-device` | [解析](parsed/2026-arxiv-befit-hardware-aware-nas.md) | 从结构搜索移除 learning-rate 字段；按同 attempted trials 重跑 random/evolution，并补 energy 与 pruning/failure ledger |
| codex_draft | [Efficiently Estimating Optimal Hyperparameter Scaling Laws through Power-Law Entropy Search](https://arxiv.org/abs/2609.01431) | 2026/arXiv v3 | `mixed-search-space`, `bayesian-optimization`, `scaling-law`, `multi-fidelity` | [解析](parsed/2026-arxiv-ples-scaling-law-hpo.md) | 分离模型规模、数据 fidelity 与训练 HPO；把 ND proxy 换成 GPU-hours/墙钟实测复核 |
| codex_draft | [Active-DiNTS: Active Differentiable Network Topology Search](https://arxiv.org/abs/2610.04787) | 2026/arXiv | `nas`, `active-learning`, `mixed-search-space`, `peak-memory` | [解析](parsed/2026-arxiv-active-dints.md) | 将 data acquisition 与 architecture search 拆轨；补实际源码、matched rerun、attempted/failed 与真实 endpoint 成本 |
| codex_draft | [Evolutionary Architecture Search for Chlorophyll-a Prediction in Lakes using Sentinel-2](https://arxiv.org/abs/2610.10496) | 2026/AutoML4EO workshop | `nas`, `mixed-search-space`, `tiny-mlp`, `evolution` | [解析](parsed/2026-arxiv-chlorophyll-mlp-mixed-search.md) | 拆成 architecture-only/recipe-only matched-budget 两轨，并补真机 latency/memory/energy |
| codex_draft | [PINNMorph: Evolving Online Adaptation Policies for Physics-Informed Neural Networks](https://arxiv.org/abs/2609.32685) | 2026/arXiv | `automl-agent`, `mixed-search-space`, `online-adaptation`, `pinn` | [解析](parsed/2026-arxiv-pinnmorph.md) | 将 topology/loss/sampling/optimizer 动作拆轨，并补 valid/rollback/duplicate 与硬件成本账本 |
| codex_draft | [Agentic Search Spaces for Tabular Machine Learning](https://arxiv.org/abs/2609.16309) | 2026/arXiv | `llm-agent`, `hpo`, `mixed-search-space`, `tabular` | [解析](parsed/2026-arxiv-agentic-search-spaces-tabular.md) | 分离 architecture/training/data/inference axes；按 wall-time/GPU/token 匹配并补 failed-trial ledger |
| codex_draft | [NOVA: A Verification-Aware Agent Harness for Architecture Evolution in Industrial Recommender Systems](https://arxiv.org/abs/2606.27243) | 2026/arXiv v3 | `llm-nas`, `recommender`, `mixed-search-space`, `verification` | [解析](parsed/2026-arxiv-nova.md) | 冻结 architecture-only 子空间，并匹配 offline eval、LLM、GPU 与墙钟预算复核 |
| codex_draft | [Self-Evolving Recommendation System: End-To-End Autonomous Model Optimization With LLM Agents](https://arxiv.org/abs/2602.10226) | 2026/RecSys | `llm-agent`, `recommender`, `mixed-search-space`, `production` | [解析](parsed/2026-recsys-self-evolving-recommendation.md) | 将 architecture/recipe/reward 三轨拆开，并补 attempted/failed/重复与计算成本账本 |
| codex_draft | [Agentic Bayesian Optimization through Surrogate-Augmented Autoresearch](https://arxiv.org/abs/2608.00316) | 2026/arXiv v2 | `agentic-bo`, `hpo`, `mixed-search-space`, `pareto` | [解析](parsed/2026-arxiv-agentic-bayesian-optimization.md) | 固定 LCBench 层数/宽度后重跑 HPO，并匹配 tokens/backend calls/墙钟成本 |
| codex_draft | [Evolving Executable Pipeline Programs for AutoML with Language Models](https://arxiv.org/abs/2608.16416) | 2026/arXiv | `automl`, `program-evolution`, `mixed-search-space` | [解析](parsed/2026-arxiv-lace-automl.md) | 保留 attempted/invalid/unique-signature 协议；不要把 pipeline search 写成 NAS |
| codex_draft | [AgentHPOBench: A Benchmark For Evaluating LLM Agents as Sequential Hyperparameter Optimizers](https://arxiv.org/abs/2607.29626) | 2026/arXiv | `hpo`, `benchmark`, `sequential-agent`, `mixed-search-space`, `test-feedback` | [解析](parsed/2026-arxiv-agenthpobench.md) | 按 architecture-only/HPO-only/mixed 拆分任务，改为 validation-only，统一可见信息并同时报告 final-step 与 best-so-far |
| codex_draft | [When Is an LLM Worth It for Hyperparameter Optimization?](https://arxiv.org/abs/2606.21641) | 2026/arXiv v2 | `hpo`, `budget-matching`, `warm-start`, `classical-baseline`, `mixed-search-space` | [解析](parsed/2026-arxiv-budget-matched-llm-hpo.md) | 获取作者代码；在固定架构上以同一 default、5+ seeds、12-trial matched budget 复现 random/TPE 与 LLM |
| codex_draft | [Bayesian Optimization with Rich Auxiliary Information via LLMs](https://arxiv.org/abs/2609.19437) | 2026/arXiv | `hpo`, `bayesian-optimization`, `llm-prior`, `mixed-search-space` | [解析](parsed/2026-arxiv-rich-auxiliary-llm-bo.md) | 固定结构字段并公开 base LLM、prior query budget、N/n/beta/sigma、tokens/费用；用完整任务表复现 validation-only HPO |
| codex_draft | [Device-First Feedback: Toward Mobile-Native LLM-Driven Neural Architecture Search](https://arxiv.org/abs/2608.00078) | 2026/arXiv | `llm-nas`, `mixed-search-space`, `hardware-aware`, `mobile`, `test-feedback` | [解析](parsed/2026-arxiv-device-first-feedback.md) | 修复并冻结dataset/latency单位与mean/median口径，改用validation-only device feedback，再做matched-budget多seed Pareto复现 |
| codex_draft | [Similarity-Guided Curriculum Fine-Tuning of LLMs for Neural Architecture Synthesis](https://arxiv.org/abs/2607.11591) | 2026/arXiv | `llm-nas`, `mixed-search-space`, `curriculum`, `code-generation`, `minhash` | [解析](parsed/2026-arxiv-similarity-guided-curriculum-nas.md) | 用typed architecture distance和固定training recipe，对progressive/random/reverse/schema-only做多seed matched-budget复现 |
| codex_draft | [Closed-Loop LLM Discovery of Non-Standard Channel Priors in Vision Models](https://link.springer.com/chapter/10.1007/978-3-032-31920-3_42) | 2026/ICPR | `llm-nas`, `mixed-search-space`, `channel-search`, `code-generation`, `one-epoch-proxy` | [解析](parsed/2026-icpr-closed-loop-channel-priors.md) | 冻结 architecture-only action contract，补 matched-budget random/evolution、5+ search seeds、full training、trajectory manifest 与完整 LLM/GPU 成本 |
| codex_draft | [LLM-Driven AutoML for Cross-Lingual Handwritten OCR: Closed-Loop Neural Architecture Search with GPT-5, GPT-4o, and Claude Sonnet 4](https://arxiv.org/abs/2607.15509) | 2025/ICCKE | `llm-nas`, `mixed-search-space`, `closed-loop`, `test-feedback` | [解析](parsed/2025-iccke-llm-ocr-automl.md) | 禁止 test feedback，拆分 architecture-only/HPO-only，并以 matched-budget 多 seed、真实设备指标和完整成本复现 |
| codex_draft | [Long-Horizon Autonomous Architecture Research with a Language-Model Agent: A Behavioural Case Study](https://arxiv.org/abs/2608.01995) | 2026/arXiv | `llm-nas`, `long-horizon`, `memory`, `mixed-search-space` | [解析](parsed/2026-arxiv-long-horizon-architecture-research.md) | 等待公开模型版本与训练代码，并做多 seed/多 workflow 对照 |
| codex_draft | [Can LLMs Beat Classical Hyperparameter Optimization Algorithms? A Study on autoresearch](https://arxiv.org/abs/2603.24647) | 2026/arXiv | `hpo`, `benchmark`, `hybrid`, `mixed-search-space` | [解析](parsed/2026-arxiv-llm-vs-classical-hpo.md) · [PDF](pdfs/2603.24647-llm-vs-classical-hpo.pdf) | 固定结构字段后再复现 TPE/CMA-ES/Centaur |

## 相邻方法：传统 HPO 与多目标基线

这些方法不使用 LLM/Agent；仅将真正固定架构的任务作为 HPO baseline，结构与训练字段混合的任务继续按 mixed-search-space 解释。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [AlignedHPO: Efficient Surrogate-Guided Loss Hyperparameter Optimization](https://arxiv.org/abs/2611.22658) | 2026/arXiv | `hpo`, `fixed-architecture`, `hypergradient`, `loss-hyperparameters`, `peak-memory` | [解析](parsed/2026-arxiv-alignedhpo-loss-hpo.md) | 作为 fixed-backbone gradient baseline；补多 seed、端到端 GPU/墙钟、失败账本，并与 random/TPE/CMA-ES matched-budget 对照 |
| codex_draft | [Multi-objective Hyperparameter Optimization with Expert Priors (PriMO)](https://arxiv.org/abs/2511.08371) | 2025/arXiv v2 | `hpo`, `multi-objective`, `multi-fidelity`, `expert-prior`, `mixed-search-space` | [解析](parsed/2025-arxiv-primo-multi-objective-hpo.md) | 只取 PD1 fixed-architecture 子集；把 100k prior construction 和在线 trials 一并计费，OpenCLIP/LCBench 单列 mixed |
| codex_draft | [ICICLE: In-Context Inference for Curve-Learning Extrapolation](https://arxiv.org/abs/2611.24469) | 2026/NeurIPS AXIOM Workshop | `hpo`, `multi-fidelity`, `freeze-thaw`, `surrogate`, `mixed-search-space` | [解析](parsed/2026-neuripsw-icicle-freeze-thaw-hpo.md) | 只取 PD1/TaskSet fixed-HPO 子集；分开计 surrogate pretraining 与在线 trials，并补 GPU-hours/failure ledger |

## 相邻方法：跨 NAS/HPO 任务的多保真 Agent

这类方法用统一 Agent 分别处理架构、训练超参或数据配置任务，但不在单个搜索空间里联合优化它们。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [AutoLLMResearch: Training Research Agents for Automating LLM Experiment Configuration](https://arxiv.org/abs/2605.11518) | 2026/arXiv | `hpo`, `transformer`, `multi-fidelity` | [解析](parsed/2026-arxiv-autollmresearch.md) · [PDF](pdfs/2605.11518-autollmresearch.pdf) | 分别复现 architecture 与 training-HPO 任务 |

## 相邻方法：Agentic BO / 黑箱优化

这类方法的 Agent 控制通用昂贵黑箱优化策略；若任务没有固定神经架构与训练配方，不能计入固定架构 HPO。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [BBOWP-Bench: Evaluating LLMs on Black-Box Optimization Word Problems](https://arxiv.org/abs/2608.02612) | 2026/arXiv v2 | `agentic-bo`, `benchmark`, `search-space-design`, `action-validity`, `budget-awareness` | [解析](parsed/2026-arxiv-bbowp-bench.md) | 复用 variable/range/optimizer validity 与 2×2 消融；在 typed Conv1d 上匹配 attempted/actions/tokens/墙钟并禁止跨轨 search space |
| codex_draft | [LLINBO: Trustworthy LLM-in-the-Loop Bayesian Optimization](https://arxiv.org/abs/2505.14756) | 2026/arXiv v3 | `agentic-bo`, `llm`, `reliability`, `physical-experiment` | [解析](parsed/2026-arxiv-llinbo-trustworthy-bo.md) | 把 uncertainty gate 映射到 typed Conv1d；匹配 evaluations、LLM calls/tokens、GPU/墙钟并做多 seed 复核 |
| codex_draft | [A Physical Testbed for Self-Driving Laboratories: Comparing Bayesian and Agentic Optimization in a Minimal Closed-Loop Color Formulation Task](https://arxiv.org/abs/2611.11690) | 2026/arXiv | `agentic-bo`, `physical-experiment`, `cost-reporting` | [解析](parsed/2026-arxiv-physical-agentic-optimization-testbed.md) | 保留 physical attempted-trial 与 API-cost ledger；统一 initial design、tool budget 并增加多 campaign seeds |
| codex_draft | [An important Bottleneck in LLM Optimizers: Principle-Level Local Optima](https://arxiv.org/abs/2610.24291) | 2026/arXiv v2 | `llm-optimizer`, `feedback`, `diversity-collapse`, `failure-ledger` | [解析](parsed/2026-arxiv-llm-principle-collapse.md) | 在 typed Conv1d space 记录 principle effective count、dominant family 与 plateau remaining budget，并做 novelty-gated matched-budget 对照 |
| codex_draft | [Large Language Models Meet Bayesian Optimization: Towards Self-evolving Wireless Digital Twins](https://arxiv.org/abs/2610.31192) | 2026/arXiv | `agentic-bo`, `kernel-discovery`, `evolution`, `memory` | [解析](parsed/2026-arxiv-llm-bo-wireless-digital-twins.md) | 补 kernel attempted/valid、LLM calls/tokens、失败与墙钟账本；在固定 BO backbone 下做 matched-cost 对照 |
| codex_draft | [A Closer Look at Agentic BBO: Benchmarking LLM Agents for Black-Box Optimization](https://arxiv.org/abs/2610.12183) | 2026/arXiv | `agentic-bo`, `benchmark`, `hpo`, `fixed-budget`, `failure-handling` | [解析](parsed/2026-arxiv-agenticbbo-bench.md) | 锁定 fixed architecture；匹配 attempted/evaluated/tokens/wall-time，并公开 invalid/retry/termination ledger |
| codex_draft | [Agentic High-Dimensional Bayesian Optimization with Hypothesis- and Evidence-Guided Search](https://arxiv.org/abs/2609.34281) | 2026/arXiv | `agentic-bo`, `high-dimensional`, `hybrid`, `strategy-selection` | [解析](parsed/2026-arxiv-hera-agentic-hdbo.md) | 等待可运行代码；在 fixed-architecture HPO 上统一 100 attempted trials、tokens、墙钟和失败账本复核 |
| codex_draft | [STaSBO: LLM-Guided Strategy Planning and Configuration Selection for Bayesian Optimization](https://arxiv.org/abs/2611.19214) | 2026/arXiv | `agentic-bo`, `strategy`, `memory`, `surrogate-selection`, `acquisition-selection` | [解析](parsed/2026-arxiv-stasbo-strategy-memory.md) | 将 history/strategy memory 映射到 typed Conv1d mutation policy；补 LLM calls/tokens/墙钟与失败账本 |
| codex_draft | [HapBO: Harnessed alpha-pi Bayesian Optimization via Expert Natural Language Priors](https://arxiv.org/abs/2611.25100) | 2026/arXiv | `agentic-bo`, `hpo`, `llm-prior`, `cost-reporting`, `mixed-search-space` | [解析](parsed/2026-arxiv-hapbo-language-priors.md) | 作为 prior-only 对照；在 fixed-backbone recipe space 匹配 attempted trials、token、墙钟和 classical baselines |

## 相邻方法：参数与训练系统优化

这类方法固定目标模型语义，但搜索 adapter 权重或分布式运行时 recipe，而不是神经架构或训练超参数；只借鉴预算、失败处理和控制面设计。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [ATTUNE: Agentic Throughput Tuning for LLM Training](https://arxiv.org/abs/2610.17528) | 2026/arXiv | `agentic-systems-tuning`, `throughput`, `gpu-hours`, `failure-ledger` | [解析](parsed/2026-arxiv-attune-throughput-tuning.md) | 复用 objective-preserving gate、重复拒绝与失败收费；补 LLM tokens、peak memory 和 energy |
| codex_draft | [How Low Can You Go: Fine-Tuning LLMs with Bayesian Optimization (LlMBO)](https://arxiv.org/abs/2610.18504) | 2026/arXiv | `bayesian-optimization`, `parameter-search`, `peft`, `memory` | [解析](parsed/2026-arxiv-llmbo-low-dimensional-finetuning.md) | 将 parameter search 与 recipe HPO 分轨；匹配 completions、initial design、GPU-hours 与 wall-time |

## 相邻方法：传统 NAS、多目标与硬件感知基线

这些方法搜索真实神经架构，但不使用 LLM/Agent；只用于协议、硬件闭环和 Pareto baseline 设计，不能支持 Agent policy 效果结论。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [Evidence-Guided Neural Architecture Selection under Uncertainty for Subject-Specific Blood Glucose Forecasting (EVIDENT)](https://arxiv.org/abs/2606.05373) | 2026/arXiv v2 | `nas`, `bayesian-evidence`, `conv1d`, `time-series` | [解析](parsed/2026-arxiv-evident-time-series-nas.md) | 作为 3–7 block Conv1d baseline；匹配 attempted trials、GPU/墙钟和真实设备 latency/memory/energy |
| codex_draft | [Evolved Spiking Neural Networks for EEG Seizure Detection](https://arxiv.org/abs/2611.03841) | 2026/arXiv | `nas`, `neuroevolution`, `spiking-neural-network`, `eeg` | [解析](parsed/2026-arxiv-evolved-snn-eeg-neuroevolution.md) | 获取代码；补 unique/invalid/failed、端到端墙钟与真实 neuromorphic latency/energy |
| codex_draft | [Evolutionary Architecture Search through Grammar-Based Sequence Alignment](https://arxiv.org/abs/2512.04992) | 2025/arXiv v2 | `nas`, `evolution`, `grammar`, `crossover` | [解析](parsed/2025-arxiv-grammar-sequence-alignment-nas.md) | 复用 grammar-valid proposal；补 invalid/duplicate、训练成本，并以 matched budget 多 seed 复核 |
| codex_draft | [AutoCompress: Automated Hardware-Guided Model Compression](https://arxiv.org/abs/2611.08290) | 2026/arXiv | `nas`, `differentiable-search`, `hardware-aware`, `real-device`, `peak-memory` | [解析](parsed/2026-arxiv-autocompress.md) | 复用 target-engine cost calibration；补 energy、多 search seeds、attempted/failed 与完整 GPU/墙钟账本 |
| codex_draft | [MCUFlowNet: Hardware-Aware Neural Architecture Search for Optical Flow on Microcontrollers](https://arxiv.org/abs/2611.08147) | 2026/ISCAS under review | `nas`, `hardware-aware`, `pareto`, `microcontroller`, `real-device` | [解析](parsed/2026-arxiv-mcuflownet.md) | 将 macro memory gate/micro latency Pareto 映射到 typed Conv1d，并补 energy、search seeds 与 proposal ledger |
| codex_draft | [TRON: Transferring Naturally Evolved Network Architectures into Neuroevolution](https://arxiv.org/abs/2610.35647) | 2026/arXiv | `nas`, `neuroevolution`, `biological-prior`, `quarantine` | [解析](parsed/2026-arxiv-tron-biological-neuroevolution.md) | 补完整 population/generations/evaluation/seed/硬件账本；消融 PPI prior、speciation 与 quarantine，并做 typed Conv1d matched-budget 复核 |
| codex_draft | [FlowGenesis: Representation-Driven Self-Organization of Neural Architectures](https://arxiv.org/abs/2610.35108) | 2026/arXiv | `adaptive-architecture`, `structural-plasticity`, `neurogenesis`, `pruning` | [解析](parsed/2026-arxiv-flowgenesis-adaptive-architecture.md) | 等待代码可访问；在 fixed-recipe Conv1d 上匹配 GPU/墙钟，比较 static/random/Flux/Agent grow-prune 并补结构失败与设备成本账本 |
| codex_draft | [MOSHO: A Native Discrete Shark-Inspired Metaheuristic for Hardware-Aware Neural Architecture Search](https://arxiv.org/abs/2610.33358) | 2026/arXiv | `nas`, `hardware-aware`, `pareto`, `archive` | [解析](parsed/2026-arxiv-mosho-hardware-nas.md) | 映射到 typed Conv1d；用真实训练/设备指标复核，并记录 unique/duplicate/failed 与端到端成本 |
| codex_draft | [QuaNAS: Uncertainty-Aware Reuse of Earlier Searches for Query-Efficient Neural Architecture Search](https://arxiv.org/abs/2610.31251) | 2026/arXiv | `nas`, `bayesian-optimization`, `transfer`, `archive`, `query-efficient` | [解析](parsed/2026-arxiv-quanas-reuse.md) | 将同-space archive prior 映射到 typed Conv1d；匹配 attempted/trained/GPU/墙钟并报告 prior mismatch 与 duplicate/invalid ledger |
| codex_draft | [Forecast Accuracy Is Not Trading Profit: Evolving Small Recurrent Networks for Stock Return Prediction](https://arxiv.org/abs/2610.07825) | 2026/arXiv | `nas`, `neuroevolution`, `small-model`, `real-device`, `energy` | [解析](parsed/2026-arxiv-small-recurrent-stock-nas.md) | 获取代码；补 per-inference energy、peak memory、duplicates/failures、多 search seeds 与 matched proposer budget |
| codex_draft | [Evolve on the Host, Predict on the Edge](https://arxiv.org/abs/2610.10038) | 2026/arXiv | `nas`, `neuroevolution`, `recurrent-network`, `real-device`, `energy` | [解析](parsed/2026-arxiv-one-nas-edge.md) | 复核 Pi latency/INA219 energy；补 host search CPU-hours、peak memory、Pareto archive 与 matched proposer budget |
| codex_draft | [Bayesian Optimization in Sequence-to-Architecture Latent Space for Zero-Shot NAS](https://arxiv.org/abs/2610.06167) | 2026/arXiv | `nas`, `bayesian-optimization`, `zero-shot`, `latent-space` | [解析](parsed/2026-arxiv-seq2arch-bo-nas.md) | 多 search seed 复核；把 VAE pretraining、retry/invalid/duplicate 与最终训练计入端到端预算 |
| codex_draft | [Coverage You Can Steer: Online Conformal Calibration for RL-Driven Hardware-Aware NAS](https://arxiv.org/abs/2610.03127) | 2026/arXiv | `nas`, `hardware-aware`, `conformal-prediction`, `evaluation-filter` | [解析](parsed/2026-arxiv-online-conformal-hw-nas.md) | 等待源码发布；在真实设备 latency/memory/energy 上复核 false-discard、Pareto/hypervolume 与端到端成本 |
| codex_draft | [LESS: Lightweight Evolutionary Supernet Search in Minutes](https://arxiv.org/abs/2610.01468) | 2026/arXiv | `nas`, `evolutionary`, `weight-sharing`, `calibration`, `duplicate-control` | [解析](parsed/2026-arxiv-less.md) | 等待作者仓库可访问；复核 proposal ledger，并把 600-epoch retraining 纳入端到端成本 |
| codex_draft | [ENAS: An Efficient Hardware-Aware Neural Architecture Search Framework for TinyML on Resource-Constrained Microcontrollers](https://arxiv.org/abs/2609.30272) | 2026/arXiv | `nas`, `hardware-aware`, `tinyml`, `memory` | [解析](parsed/2026-arxiv-enas-tinyml.md) | 补 time-matched extended search、cache/invalid ledger 与真实 on-board latency/energy，再映射到 Conv1d typed baseline |
| codex_draft | [FINNAS: FINN-Guided Hardware-Aware NAS and Pruning for FPGA Jet Substructure Classification](https://arxiv.org/abs/2609.16367) | 2026/ICECS | `nas`, `evolutionary`, `hardware-aware`, `fpga` | [解析](parsed/2026-icecs-finnas.md) | 补 random/accuracy-only/Pareto matched-budget 与多 search seeds，并完整报告 proxy/真实硬件/训练成本 |
| codex_draft | [Efficient Hessian-Free Methods for Multi-Objective Bilevel Optimization with Nonconvex Lower Level](https://arxiv.org/abs/2608.12704) | 2026/arXiv v3 | `nas`, `multi-objective`, `darts`, `hypervolume` | [解析](parsed/2026-arxiv-momeha-multi-objective-nas.md) | 获取代码并补最终离散架构、多 seed、真实设备指标和统一 GPU/墙钟预算 |

## 相邻方法：NAS Evaluator / Proxy Discovery

这类方法优化架构评分器或代理程序，而不是直接提出神经架构；其 discovery 成本必须与下游架构搜索成本分开。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [Evolutionary One-Step Generators: Fast and Diverse Sampling for Discrete Design](https://arxiv.org/abs/2610.08367) | 2026/arXiv | `nas`, `proposal-generator`, `evolutionary-strategy`, `duplication-control` | [解析](parsed/2026-arxiv-evolutionary-one-step-generators.md) | 以 matched objective-evaluation/wall-time 复核 canonical-hash valid-and-unique yield，并把 generator training 摊入成本 |
| codex_draft | [Bi-EZP: LLM-Guided Bilevel Program Evolution for Ensemble Zero-Cost Proxy Discovery](https://arxiv.org/abs/2608.21927) | 2026/arXiv | `llm-nas`, `zero-cost-proxy`, `program-evolution`, `cma-es` | [解析](parsed/2026-arxiv-bi-ezp.md) | 多 seed 复核 proxy fidelity，并统一计入 LLM/CMA-ES/proxy extraction 与下游 search 成本 |

## 邻接基准：MLE Agent

端到端 MLE Agent 可以同时改数据、代码、模型和训练流程，不能直接作为固定架构 HPO 的证据。

| Status | Paper | Year/Venue | Tags | Note | Next action |
|---|---|---|---|---|---|
| codex_draft | [ArchPilot: A Proxy-Guided Multi-Agent Approach for Machine Learning Engineering](https://openreview.net/forum?id=6rEuy1CXQ1) | 2026/ICLR MALGAI Workshop | `mle-agent`, `mixed-search-space`, `multi-agent`, `mcts`, `proxy-evaluation`, `memory` | [解析](parsed/2026-iclrw-archpilot-proxy-mle-agent.md) | 收窄为 typed architecture-only 动作；补 candidate/failure/duplicate ledger、search seeds、LLM tokens/cost 与端到端 GPU/墙钟预算 |
| codex_draft | [NeoResearch: Literature- and Experience-Guided Autonomous Time Series Model Discovery](https://arxiv.org/abs/2611.18235) | 2026/arXiv | `mle-agent`, `automl-agent`, `mixed-search-space`, `memory`, `time-series` | [解析](parsed/2026-arxiv-neoresearch-time-series-model-discovery.md) | 拆开 architecture/recipe/data-code 轨；复用跨任务经验库，补 attempted/failure/duplicate 与 GPU/token/墙钟成本 |
| codex_draft | [Agent Stack for ML Training Lifecycle: Generation, Validation, and Optimization](https://arxiv.org/abs/2611.00384) | 2026/arXiv | `mle-agent`, `automl-agent`, `mixed-search-space`, `production`, `memory` | [解析](parsed/2026-arxiv-linkedin-agent-stack.md) | 分离 architecture-only/recipe-only；复用 fixed-incumbent rounds、external ledger 与 failure repair，补 matched-budget 对照 |
| codex_draft | [AutoRSE: Evaluating LLM Agents as Recommendation Engineers for Self-Evolving Recommender Systems](https://arxiv.org/abs/2610.37228) | 2026/arXiv | `mle-agent`, `automl-agent`, `hpo`, `trajectory` | [解析](parsed/2026-arxiv-autorse-mle-agent.md) | 保留 failed attempts；拆分 architecture/recipe actions，并匹配 GPU、token、wall-time 与多 seed |
| codex_draft | [Tree-Structured Synergy of Large Language Models and Bayesian Optimization for Efficient CASH](https://arxiv.org/abs/2601.12355) | 2026/NeurIPS | `automl-agent`, `cash`, `mcts`, `memory`, `reflection` | [解析](parsed/2026-neurips-lb-mcts-cash.md) | 固定算法族后复核短期记忆与 proposer 切换；补 attempted/failed/tokens/wall-time 完整账本 |
| codex_draft | [An LLM-Assisted AutoML Framework for Intrusion Detection in IoT Networks](https://arxiv.org/abs/2609.23097) | 2026/arXiv | `automl-agent`, `hpo`, `cash`, `bounded-policy` | [解析](parsed/2026-arxiv-llm-assisted-automl-iot-ids.md) | 固定数据处理、feature space 和模型族后，与 random/TPE/CMA-ES/pure LLM 做多 seed matched-budget 复核 |
| codex_draft | [MLAgentBench: Evaluating Language Agents on Machine Learning Experimentation](https://arxiv.org/abs/2310.03302) | 2023/arXiv | `benchmark`, `mle-agent` | [解析](parsed/2023-arxiv-mlagentbench.md) · [PDF](pdfs/2310.03302-mlagentbench.pdf) | 将失败类型纳入 Agent 评测 |

## 状态定义

- `inbox`：已收集、尚未通读；
- `codex_draft`：已由 Codex 生成初稿、尚未完成人工证据核验；
- `reading`：正在阅读并填写笔记；
- `retained`：已提炼出可引用结论、局限和行动项；
- `reproduced`：已运行公开代码或重现关键实验。

每篇 retained/reproduced 论文都必须链接到对应笔记文件。NAS 论文优先记录层次化搜索空间、Pareto 指标和动作合法性；HPO 论文优先记录固定架构、trial/训练/GPU/LLM 预算、best-so-far 和经典 HPO 基线。两类结论不得互相替代。

## 主题档案

- 两条独立主线及当前停止线见 [研究课题边界](../topics/README.md)；
- `hpo` 标签的论文由主题档案 [LLM 辅助的超参数优化](../topics/llm-hpo-training-automation.md) 统一组织；
- `hardware-aware` / 边缘部署方向由 [边缘视觉小模型](../topics/edge-vision-small-models.md) 统一组织。
