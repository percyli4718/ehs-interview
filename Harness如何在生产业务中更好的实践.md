# Harness 如何在生产业务中更好实践：从 AI Agent 到 GraphRAG 的 EHS 系统改造

> **作者注**：本文基于作者在广汽集团 EHS 智能安保决策中台（美的集团外派）的生产实践，结合 Harness.io 平台理念、Anthropic 三 Agent 架构、字节 DeerFlow 多智能体框架，提炼出一套可复用的企业级 AI 系统方法论。适合准备 AI 应用架构师、AI 大模型开发工程师面试的读者，也适合对 Multi-Agent 落地感兴趣的工程师。

---

## 引言：为什么 AI 越用越累？

2026 年初，Harness 发布了一份报告：73% 的工程负责人承认，他们的团队几乎没有标准化的"黄金路径"（Golden Paths）。与此同时，45% 重度使用 AI 编码工具的团队确实感受到了开发加速，但下游的安全、测试、部署流程却跟不上。

Harness 把这个现象称为 **AI Velocity Paradox（AI 速度悖论）**：代码写得越来越快，交付却越来越慢。

这个问题不只是 DevOps 的困境。在 AI 应用开发领域，我们看到了更极端的版本：

- Prompt 写了几百版，效果时好时坏
- RAG 系统跑通了 demo，一上生产就召回一堆不相关内容
- 多 Agent 协作的 PPT 很漂亮，实际跑起来死锁、超时、幻觉全来了

**本文要回答的核心问题**：如何让 AI 系统在生产环境中稳定、可控、可度量地运转？

我从一个真实项目 —— 广汽集团 EHS（Environment, Health & Safety）智能安保决策中台出发，结合 Harness 的工程理念、Anthropic 的三 Agent 架构、字节的 DeerFlow 框架，给出一套可落地的实践方法。

---

## 一、Harness 工程理念：从"能跑"到"可控"

### 1.1 什么是 Harness Engineering？

"Harness" 这个词在 AI 领域有两层含义：

**第一层：Harness.io 平台**。一个 AI-Native 的 DevOps 平台，提供 CI/CD、安全扫描、成本监控、AI Agent 编排等能力。它的核心理念是：**把最佳实践编码成可复用的模板，而不是让每个团队重新发明轮子。**

**第二层：Harness 架构模式**。指为 AI Agent 设计的"缰绳"系统 —— 约束、工具调用、记忆管理、验证循环。Anthropic 在 2026 年 3 月发表的技术博客《[Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps)》中，提出了经典的 **三 Agent 架构**：

| Agent 角色 | 职责 | 类比 |
|-----------|------|------|
| **Planner（规划者）** | 分解任务、制定策略、决定下一步 | 项目经理 |
| **Generator（生成者）** | 执行具体任务、产出代码/内容 | 开发工程师 |
| **Evaluator（评估者）** | 验证产出质量、给出反馈、决定是否需要返工 | QA + Code Reviewer |

这三个 Agent 各司其职，形成一个闭环：

```
Planner → Generator → Evaluator → (feedback) → Generator → ...
   ↑                                            |
   └────────── (Evaluator 通过后) ←──────────────┘
```

**关键洞察**：单一 Agent 做所有事情，上下文会爆炸，质量会下降。分工 + 循环验证，才是长周期任务的正确姿势。

### 1.2 Golden Paths（黄金路径）

Harness 的另一个核心理念是 **Golden Paths**：把经过验证的最佳实践封装成可复用的 Pipeline 模板，团队"引用"而非"复制"。

在 AI 应用开发中，Golden Paths 对应什么？

- 一个经过验证的 RAG Pipeline 模板（检索 → 融合 → 重排序 → 生成）
- 一套标准化的 Prompt 版本管理流程
- 一组默认的超时、重试、降级策略

**核心原则**：不要每次都从零开始。把跑通的模式固定下来，新项目基于模板启动。

### 1.3 五层软件供应链安全

Harness 在《[Architecting Trust](https://www.harness.io/blog/architecting-trust-the-blueprint-for-a-golden-standard-software-supply-chain)》一文中提出五层安全模型：

```
Governance（治理） → Build（构建） → Artifact（制品） → Deploy（部署） → Runtime（运行时）
```

这个模型可以直接映射到 AI 应用：

| 层级 | 传统 DevOps | AI 应用映射 |
|------|------------|------------|
| Governance | 策略定义 | Prompt 安全策略、数据合规审查 |
| Build | CI Pipeline | 模型训练 Pipeline、评估 Pipeline |
| Artifact | Docker Image | 微调后的模型权重、Prompt 模板版本 |
| Deploy | CD Pipeline | 模型灰度发布、A/B 测试 |
| Runtime | 运行时监控 | 幻觉检测、Token 用量监控、LangFuse 追踪 |

---

## 二、多 Agent 模式的三种典型架构

### 2.1 Anthropic 三 Agent Harness：规划-执行-评估

Anthropic 的三 Agent 架构适合**长时间自主运行**的任务。

**典型场景**：让 AI 自主开发一个完整的全栈应用，持续数小时。

**运作方式**：
1. Planner 读取需求文档，拆解为任务列表
2. Generator 逐个执行任务（写代码、运行测试）
3. Evaluator 检查每个任务的完成质量
4. 如果不合格，反馈给 Generator 修正
5. 全部通过后，Planner 决定下一步

**在 EHS 项目中的映射**：我们的 AutoResearch Prompt 优化模块正是这个模式的缩影：

```python
# python/ai_service/prompts/optimizer.py 核心循环
for round in range(max_rounds):
    mutated = mutate(prompt)          # Generator: 生成新 Prompt
    score = verify(mutated, dataset)  # Evaluator: 评估效果
    if score > best_score:            # Planner: 决策是否保留
        best_prompt = mutated
        best_score = score
    if converged: break
```

### 2.2 字节 DeerFlow 2.0：超级 Agent 操作系统

ByteDance 开源的 [DeerFlow 2.0](https://github.com/bytedance/deer-flow) 是另一种思路。它不是一个简单的多 Agent 框架，而是一个 **Agent 操作系统**。

**核心架构特点**：

| 特性 | 说明 |
|------|------|
| **分层异步设计** | 顶层 Agent 分析需求 → 拆解任务 → 分发子 Agent 并行执行 |
| **沙箱隔离** | 每个子 Agent 运行在独立 Docker 容器中，互不干扰 |
| **持久化记忆** | Agent 跨会话保持记忆，重复任务表现越来越好 |
| **可扩展技能系统** | 模块化插件，按需加载 Coding、Research 等能力 |
| **基于 LangGraph** | 使用有向图管理 Agent 状态流转，天然支持复杂工作流 |

**DeerFlow v1 到 v2 的进化**：
- v1：专注深度研究自动化（搜索 + 爬虫 + 总结）
- v2：完全重写，零代码继承，通用 Agent 操作系统

**关键洞察**：DeerFlow 的"超级 Agent + 子 Agent"模式，适合需要**并行处理多个子任务**的场景。

### 2.3 Harness DevOps Agent：企业级自主 Worker

Harness 的 [DevOps Agent](https://developer.harness.io/docs/platform/harness-ai/devops-agent) 代表了第三种模式：**AI 作为自主 Worker**。

它不只是"助手"，而是能：
- 自主创建和修改 CI/CD Pipeline
- 在 Pipeline 中执行构建、部署、测试、修复、优化
- 用自然语言理解运维需求并自动执行

**2026 年 3 月，Workday 选择 Harness 作为企业级 Agentic AI 软件交付平台**，标志着这种模式进入大规模生产验证阶段。

---

## 三、EHS 系统改造：从理论到实践

### 3.1 项目背景

**EHS（Environment, Health & Safety）智能安保决策中台**，服务于广汽集团的生产安全管理。核心需求：

- 监控摄像头实时识别安全隐患（火灾、泄漏、未戴安全帽等）
- 基于 GraphRAG 检索关联文档、预案、责任人
- 生成处置建议报告
- 支持多模态输入（图像 + 视频 + 文本）

**技术栈**：
- 后端：FastAPI (Python) + Spring Cloud Gateway (Java)
- 检索层：Elasticsearch (BM25) + Milvus (向量) + Neo4j (知识图谱)
- AI 层：vLLM 推理 + QLoRA 微调 + BGE 嵌入/重排序
- 可观测性：LangFuse (LLM 追踪) + MLflow (实验管理)
- 前端：React 18 + TypeScript + TailwindCSS

### 3.2 改造一：GraphRAG 检索从"字符串拼接"到"多模态驱动"

**问题**：最初的实现中，多模态处理只是把图像识别结果转成字符串，拼接到用户查询后面传给检索引擎。这不是真正的"多模态推理"。

**Harness 理念应用**：把多模态识别结果作为**结构化输入**，驱动三路检索的每一个环节。

**改造后的架构**：

```
摄像头图像
    ↓
MultimodalProcessor（图像/视频识别）
    ↓
MultimodalContext {
    objects: ["灭火器", "烟雾"],      # 检测到的物体
    hazards: ["火灾", "泄漏"],         # 识别到的危险
    actions: ["冒烟", "泄漏"],         # 观察到的行为
    summary: "监控画面显示仓库区域有烟雾"
}
    ↓
MultimodalEnhancer（多模态增强器）
    ↓
┌─────────────────────────────────────────────┐
│ Neo4j 图谱推理  │ 用 hazards 驱动图谱遍历    │
│ ES BM25 增强    │ 用 objects/hazards 加权搜索│
│ Milvus 语义检索 │ 用增强后的语义向量召回     │
└─────────────────────────────────────────────┘
    ↓
RRF 融合（多模态来源加权）
    ↓
BGE 重排序
    ↓
Top-K 文档（关联设备、预案、疏散路线、责任人）
```

**关键代码设计**：

```python
# graph_rag_service.py - multimodal_retrieve 方法
async def multimodal_retrieve(
    self,
    query: str,
    context: MultimodalContext,
    top_k: int = DEFAULT_TOP_K,
) -> List[Document]:
    """多模态增强的三路检索"""
    # 1. 多模态增强：将 Context 转换为各检索引擎可用的格式
    enhanced = MultimodalEnhancer.enhance(query, context)

    # 2. 三路并行检索（每路由多模态数据驱动）
    neo4j_results = self.neo4j_retriever.search_hazards(
        enhanced.neo4j_hazards_zh, depth=3
    )
    es_results = self.es_retriever.search_with_boost(
        enhanced.es_user_query,
        enhanced.es_hazard_terms_zh,    # 危险关键词加权
        enhanced.es_object_terms_zh,     # 物体关键词加权
        enhanced.es_hazard_boost,
        enhanced.es_object_boost,
    )
    milvus_results = self.milvus_retriever.search(
        enhanced.milvus_enhanced_query
    )

    # 3. 多模态加权 RRF 融合
    fused = self.rrf_fusion.merge_with_multimodal_weights(
        [es_results, milvus_results, neo4j_results],
        sources=["es", "milvus", "neo4j"],
        multimodal_boost=1.2,  # 多模态触发的结果获得更高权重
    )

    # 4. BGE 重排序
    return self.bge_reranker.rerank(query, fused[:top_k])
```

**为什么这比字符串拼接好？**

| 维度 | 字符串拼接 | 多模态驱动 |
|------|-----------|-----------|
| Neo4j | 无法利用图谱结构 | 用 hazard 节点直接遍历关联关系 |
| ES BM25 | 关键词淹没在长文本中 | 危险词和物体词分别加权 |
| Milvus | 语义向量被冗余文本稀释 | 增强后的 query 更精准 |
| 融合 | 所有来源平等 | 多模态触发的来源获得更高权重 |

### 3.3 改造二：Prompt 版本管理 —— AI 的 Golden Path

**Harness 理念**：把最佳实践编码为可复用模板。

**在 EHS 中的实践**：我们实现了 `PromptRegistry` —— 一个 Prompt 版本管理系统。

```
python/ai_service/prompts/
├── registry.py              # Prompt 注册、加载、版本管理
├── optimizer.py             # AutoResearch 自动优化循环
└── templates/
    ├── risk_perception_v1.yaml
    ├── risk_perception_v2.yaml
    └── incident_report_v1.yaml
```

**AutoResearch 优化循环**（借鉴 Anthropic Evaluator 角色）：

```
初始 Prompt → Mutate(变异) → Verify(验证) → Keep/Discard
                    ↓
           收敛? → 保存最优版本 → 用于 QLoRA 微调
```

这个循环本质上是 **Generator（Mutate）+ Evaluator（Verify）+ Planner（决策）** 的三 Agent 模式，只不过在 Prompt 优化这个子任务上实现了。

### 3.4 改造三：容错与降级 —— 生产系统的必修课

**Harness 理念**：运行时安全要求系统在任何情况下都能"优雅降级"。

**EHS 中的实践**：

```python
# graph_rag_service.py - 三路检索的容错设计
async def _safe_retrieve(retriever, timeout=60.0) -> List[Document]:
    """每路检索独立超时，故障不影响整体"""
    try:
        return await asyncio.wait_for(
            retriever.search(query, top_k),
            timeout=timeout
        )
    except asyncio.TimeoutError:
        logger.warning(f"{retriever.__class__.__name__} 超时")
        return []  # 优雅降级：返回空结果
    except Exception as e:
        logger.error(f"{retriever.__class__.__name__} 失败: {e}")
        return []

# 三路并行，一路挂了不影响其他两路
es, milvus, neo4j = await asyncio.gather(
    _safe_retrieve(self.es_retriever),
    _safe_retrieve(self.milvus_retriever),
    _safe_retrieve(self.neo4j_retriever),
)
```

**关键设计决策**：

1. **每路独立超时**：60 秒（首次调用需加载 BGE 模型，约 39 秒）
2. **故障隔离**：一路失败不影响其他两路
3. **降级策略**：超时/失败时返回空列表，RRF 融合自动调整权重
4. **重排序降级**：BGE 重排序失败时，退回原始 RRF 排序结果

---

## 四、面试 Q&A：从实践中提炼的深度回答

### Q1: 你如何理解 Multi-Agent？在实际项目中怎么用？

**回答框架**（从概念到实践）：

Multi-Agent 不是"多个 LLM 一起聊天"。它是**任务分解 + 职责分离 + 循环验证**的工程模式。

我在 EHS 项目中实际应用了三种 Multi-Agent 模式：

**第一种：Anthropic 三 Agent 模式（规划-执行-评估）**
- 应用在我们的 AutoResearch Prompt 优化模块
- Planner 决定优化方向，Generator 生成新 Prompt，Evaluator 验证效果
- 核心价值：单一 Prompt 迭代从手动几百次变成自动收敛

**第二种：DeerFlow 超级 Agent 模式（分层并行）**
- 应用在我们的 GraphRAG 三路检索
- 顶层协调器分发任务给 ES、Milvus、Neo4j 三个"子 Agent"并行执行
- 核心价值：检索延迟从串行 6 秒降到并行 2 秒

**第三种：Harness 自主 Worker 模式（端到端自动化）**
- 应用在我们的 `auto_prompt_optimize.py` 脚本
- 从 Prompt 加载 → 优化 → 训练数据生成 → QLoRA 微调，全流程自动化
- 核心价值：一次配置，自动完成整个优化-微调链路

**关键洞察**：选择哪种模式取决于任务特征：
- 需要长时间自主运行 → 三 Agent（规划/执行/评估分离）
- 需要并行处理多个子任务 → 超级 Agent（分层分发）
- 需要端到端自动化 → 自主 Worker（Pipeline 编排）

### Q2: GraphRAG 和普通 RAG 的区别是什么？为什么选 GraphRAG？

**回答**：

普通 RAG 是"一句话搜索"：用户 query → 向量/关键词检索 → 返回相似文档。

GraphRAG 是"理解关系后的搜索"：用户 query → 知识图谱推理 → 找到关联实体 → 召回关联文档 → 融合排序。

**在 EHS 场景中的差异举例**：

用户问："仓库起火了怎么办？"

- **普通 RAG**：搜索包含"仓库""火灾"的文档，返回 3-5 篇相似文章
- **GraphRAG**：
  1. Neo4j 识别"火灾"节点 → 找到关联的"灭火器""喷淋系统""疏散路线A""安全负责人张三"
  2. ES 检索包含"仓库火灾处置预案"的文档
  3. Milvus 语义检索"类似历史事故案例"
  4. RRF 融合 + 重排序后，返回：处置预案 + 设备清单 + 疏散路线 + 责任人 + 历史案例

**为什么选 GraphRAG**：安全场景不是"找相似文章"，而是"找到所有关联信息"。GraphRAG 通过知识图谱的关系遍历，确保不遗漏关键信息（比如"谁负责响应"、"疏散路线在哪"）。

### Q3: 生产环境中的 RAG 系统，你最关注哪些指标？

**回答**：

我关注四个层面的指标：

**1. 检索质量**：
- Hit Rate（命中率）：Top-K 文档中包含正确答案的比例
- MRR（Mean Reciprocal Rank）：正确答案的排名倒数均值
- 每路检索贡献占比：如果 Milvus 占 90%，ES 和 Neo4j 是摆设，说明融合有问题

**2. 延迟**：
- P50 / P99 延迟：用户感知的响应速度
- 首字延迟（TTFT）：流式输出时第一个 token 的时间
- 模型加载冷启动：首次调用 BGE 模型需要 39 秒，需要预热或超时管理

**3. 稳定性**：
- 三路检索各自的成功率
- 降级触发频率：超时/失败时降级到原始排序的次数
- 错误率：422（验证失败）、500（服务错误）的比例

**4. 业务指标**：
- 多模态识别准确率：物体检测的 precision/recall
- 报告采纳率：AI 生成的处置建议被安全员采纳的比例

**实际数据**（EHS 项目）：
- P50 延迟：~2 秒（模型已缓存）
- 首次调用：~39 秒（BGE 模型加载）
- 三路检索贡献：ES 30% + Milvus 40% + Neo4j 30%（经过 RRF 调优后）

### Q4: 如何处理 AI 系统的"冷启动"问题？

**回答**：

冷启动问题在 EHS 项目中有两个层面：

**层面一：模型加载冷启动**
- BGE 模型首次加载需要 ~39 秒
- 解决方案：
  1. 服务启动时预热加载（lifespan 中初始化）
  2. 超时管理：`RETRIEVER_TIMEOUT = 60s`（给首次加载留足时间）
  3. 前端提示：首次请求显示"正在初始化 AI 引擎，首次加载需要约 40 秒"

**层面二：数据冷启动（没有足够训练数据时如何做微调）**
- 解决方案：
  1. 用 AutoResearch 优化 Prompt，用最优 Prompt 生成合成训练数据
  2. QLoRA 轻量微调：在 7B/14B 模型上用 LoRA 适配器，显存需求从 80GB 降到 24GB
  3. 少样本学习：用 50-100 条高质量样本即可初见效果

**层面三：知识图谱冷启动（没有图谱数据时如何做 GraphRAG）**
- 解决方案：
  1. 从现有文档中抽取实体关系（设备、危险、预案、人员）
  2. 用 LLM 辅助抽取：`LLM(doc) → (实体, 关系) → Neo4j`
  3. 渐进式丰富：每次用户交互中识别到的新实体，反馈到图谱中

### Q5: 如果让你从零设计一个企业级 AI 系统，你会怎么做？

**回答**（结合 Harness 五层模型）：

我会按照 Harness 的五层软件供应链模型来设计：

**第一层 Governance（治理）**：
- 定义 Prompt 安全策略（不输出敏感信息）
- 数据合规审查（摄像头数据脱敏）
- 审计日志（所有 AI 决策可追溯）

**第二层 Build（构建）**：
- 标准化的模型训练 Pipeline（数据清洗 → 训练 → 评估 → 注册）
- Prompt 版本管理 + AutoResearch 自动优化
- CI/CD 中包含 LLM 评估测试

**第三层 Artifact（制品）**：
- 模型权重版本化（MLflow 管理）
- Prompt 模板版本化（PromptRegistry）
- 知识图谱快照（Neo4j backup）

**第四层 Deploy（部署）**：
- 模型灰度发布（新旧模型并行，逐步切流）
- A/B 测试（不同 Prompt 版本的效果对比）
- 回滚策略（新版本效果下降时自动回退）

**第五层 Runtime（运行时）**：
- LangFuse 追踪每次 LLM 调用
- 幻觉检测（输出与检索文档的一致性校验）
- Token 用量监控（成本控制）
- 健康检查（/health 端点 + 定期探测）

**这套设计的核心价值**：每个层都有明确的职责和度量标准，不依赖"感觉"，而是依赖数据和自动化流程。这就是 Harness 说的"把最佳实践编码成模板"。

---

## 五、总结：从"能用"到"好用"的三个跃迁

### 跃迁一：从单一到分工

不要试图让一个 LLM 做所有事情。Anthropic 的三 Agent 架构、DeerFlow 的超级 Agent 模式、Harness 的自主 Worker，本质都是**把大任务拆成小任务，让专门的 Agent 做专门的事**。

EHS 实践：GraphRAG 三路检索（ES 管关键词、Milvus 管语义、Neo4j 管关系），每路各司其职，RRF 融合后重排序。

### 跃迁二：从手动到自动化

不要手动调 Prompt。把调参过程变成自动化循环：生成 → 评估 → 保留/丢弃 → 收敛。

EHS 实践：AutoResearch 模块自动优化 Prompt，收敛后用于 QLoRA 微调，整个流程一键执行。

### 跃迁三：从脆弱到韧性

生产环境一定会出问题。网络超时、服务宕机、模型幻觉。好的系统不是"不出错"，而是"出错后优雅降级"。

EHS 实践：三路检索各自超时隔离，一路挂了不影响其他两路；重排序失败退回原始排序；前端明确提示用户当前状态。

---

## 参考来源

1. Harness.io 官方博客: [Overcoming the AI Velocity Paradox in Security](https://www.harness.io/blog/overcoming-the-ai-velocity-paradox-in-security)
2. Harness.io: [The AI Velocity Paradox: When Faster Code Starts to Break the Delivery System](https://www.harness.io/blog/when-faster-code-starts-to-break-the-delivery-system)
3. Harness.io: [Architecting Trust: Golden Standard Software Supply Chain](https://www.harness.io/blog/architecting-trust-the-blueprint-for-a-golden-standard-software-supply-chain)
4. Anthropic Engineering: [Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps)
5. InfoQ: [Anthropic Designs Three-Agent Harness Supports Long-Running](https://www.infoq.com/news/2026/04/anthropic-three-agent-harness-ai/)
6. ByteDance DeerFlow: [GitHub 开源仓库](https://github.com/bytedance/deer-flow)
7. Harness Developer Hub: [DevOps Agent 文档](https://developer.harness.io/docs/platform/harness-ai/devops-agent)
8. Harness Blog: [Harness AI February 2026 Updates](https://www.harness.io/blog/harness-ai-february-2026-updates)
9. MarkTechPost: [Bytedance Releases DeerFlow 2.0: SuperAgent Harness](https://www.marktechpost.com/2026/03/09/bytedance-releases-deerflow-2-0-an-open-source-superagent-harness-that-orchestrates-sub-agents-memory-and-sandboxes-to-do-complex-tasks/)
10. Medium: [The $9 Disaster: What Anthropic's Harness Design Paper Teaches Us](https://medium.com/@richardhightower/the-9-disaster-what-anthropic-harness-design-paper-teaches-us-about-building-autonomous-ai-2f76c3d86dd9)
11. Press Release: [Harness Report Reveals AI Coding Accelerates Development (March 2026)](https://www.prnewswire.com/news-releases/harness-report-reveals-ai-coding-accelerates-development-devops-maturity-in-2026-isnt-keeping-pace-302710937.html)

---

> **关于作者**：10 年 + Java 后端经验（世界 500 强），AI 大模型应用开发工程师。曾参与广汽集团 EHS 智能安保决策中台（美的集团外派）的 AI 系统设计与落地。本文所有代码和架构均为生产实践总结，项目代码已开源至 GitHub。
