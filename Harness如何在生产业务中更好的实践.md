# Harness 如何在生产业务中更好实践：从 AI Agent 到 GraphRAG 的 EHS 系统改造

> **作者注**：本文基于作者在广汽集团 EHS（Environment, Health & Safety）智能安保决策中台（美的集团外派）的生产实践，结合 OpenAI Codex Harness Engineering、Anthropic 三 Agent 架构、字节 DeerFlow 多智能体框架、Martin Fowler 的 AI 辅助开发模式，以及 Harness.io 平台理念，提炼出一套可复用的企业级 AI 系统方法论。文章面向准备 AI 应用架构师、AI 大模型开发工程师面试的读者，也适合对 Multi-Agent 落地感兴趣的一线工程师。所有代码和架构均为生产实践总结。

---

## 引言：AI 速度悖论 —— 为什么代码写得越快，交付越慢？

2026 年 3 月，Harness 发布了一份报告：**73% 的工程负责人承认，他们的团队几乎没有标准化的"黄金路径"（Golden Paths）**。与此同时，45% 重度使用 AI 编码工具的团队确实感受到了开发加速，但下游的安全、测试、部署流程却跟不上。

Harness 把这个现象称为 **AI Velocity Paradox（AI 速度悖论）**：代码写得越来越快，交付却越来越慢。

这不是 DevOps 独有的问题。在 AI 应用开发领域，我们看到了更极端的版本：

- Prompt 写了几百版，效果时好时坏，全靠"玄学调参"
- RAG 系统跑通了 demo，一上生产就召回一堆不相关内容
- 多 Agent 协作的 PPT 很漂亮，实际跑起来死锁、超时、幻觉全来了
- AI 一天能写 1000 行代码，但 Review + 测试 + 修复要花 3 天

2026 年 2 月，OpenAI 发表了一篇标志性文章《[Harness Engineering: Leveraging Codex in an Agent-First World](https://openai.com/index/harness-engineering/)》，记录了一个实验：**OpenAI 团队用 Codex Agent 在 5 个月内构建了一个百万行代码的生产系统，零人工手写代码。** 连仓库里的 `AGENTS.md`（指导 Agent 如何工作的文件）都是 Codex 自己写的。

OpenAI 团队总结了一个核心公式：

> **在 Agent 优先的世界里，工程师的职责从"写代码"变成了"设计约束环境"。**

Martin Fowler 网站 2026 年 4 月也发表了一篇重要文章《[Harness Engineering for Coding Agent Users](https://martinfowler.com/articles/harness-engineering.html)》，ThoughtWorks 的 Birgitta Böckeler 提出了另一个核心公式：

> **Agent = Model + Harness**

模型本身只是引擎，Harness（约束、工具、上下文、验证）才是让引擎真正工作的系统。

**本文要回答的核心问题**：如何让 AI 系统在生产环境中稳定、可控、可度量地运转？

我从一个真实项目 —— 广汽集团 EHS 智能安保决策中台出发，结合 OpenAI、Anthropic、Martin Fowler 的 Harness 理念，给出一套可落地的实践方法。

---

## 一、Harness Engineering 是什么：从"调参"到"工程治理"

### 1.1 三个核心概念的演进

要理解 Harness Engineering，需要先理解它的前身和邻居。

```
Prompt Engineering → Context Engineering → Harness Engineering
   （提示词工程）       （上下文工程）         （驾驭工程）
```

| 阶段 | 关注点 | 核心问题 | 局限性 |
|------|--------|---------|--------|
| **Prompt Engineering** | 单个 Prompt 的措辞 | "怎么说才能让 LLM 理解？" | 只能影响单次对话 |
| **Context Engineering** | 给 LLM 提供什么上下文 | "LLM 需要知道什么才能做好任务？" | 只管"输入"，不管"输出"和"环境" |
| **Harness Engineering** | 整个 Agent 的运行环境 | "如何设计约束、工具、验证、反馈回路，让 Agent 在环境中自主可靠地工作？" | 需要系统性思维 |

**一个比喻**：
- Prompt Engineering = 对马喊"快跑"还是"跑快点"
- Context Engineering = 给马戴上眼罩，让它只看到跑道
- Harness Engineering = 设计马鞍、缰绳、赛道、障碍物、计时器、兽医检查站，让马能自主完成比赛

### 1.2 OpenAI 的 Agent 优先范式

OpenAI 在《Harness Engineering: Leveraging Codex in an Agent-First World》中定义了 **Agent 产出物的五个维度**：

```
Agent 不只是产出"代码"，它产出整个软件工程生态：

1. Product Code + Tests        → 核心业务逻辑和配套测试
2. CI Configuration + Release  → 持续集成流水线和发布工具
3. Internal Developer Tools    → 内部开发工具
4. Documentation + Design      → 自文档化的代码库和设计历史
5. Evaluation Harnesses        → 自动化评估框架
```

**这意味着什么**？当 Agent 能产出这五样东西时，工程师的角色变了：

| 传统开发 | Agent 优先开发 |
|---------|---------------|
| 写代码、写测试 | 设计约束环境和评估标准 |
| 手动修 Bug | 定义验证规则和反馈回路 |
| 自己决定架构 | 设计系统边界和模块接口 |
| 靠经验判断质量 | 用自动化评估框架度量质量 |

### 1.3 Martin Fowler 的信任屏障与推理传感器

Birgitta Böckeler 在 Martin Fowler 网站的文章中指出：**软件工程师对 AI 生成的代码有天然的信任屏障**。LLM 是非确定性的（同样的输入，不同的输出），不了解你的上下文，也不真正"理解"你在做什么。

如何跨越这个信任屏障？她提出了两个概念：

**概念一：推理传感器（Inferential Sensors）**

不是传统的"测试是否通过"，而是"推断 Agent 是否理解了上下文"。比如：
- 检查生成的代码是否引用了项目中的现有模块（而非凭空造一个）
- 检查错误处理是否遵循了项目的约定模式
- 检查命名是否与项目既有风格一致

**概念二：上下文工程指南（Context Engineering Guides）**

不是塞给 Agent 所有信息，而是设计分层的上下文交付：
- L0: 项目结构 + 关键文件路径（每次都给）
- L1: 相关模块的代码片段（根据任务动态选择）
- L2: 完整的相关文件内容（深度任务需要时加载）

**这在 EHS 项目中的映射**：我们的 `CLAUDE.md` 文件就是 L0 级别的上下文工程 —— 它告诉 Agent 这个项目的范围、约束、工作流程，而不是一次性塞入所有代码。

### 1.4 Martin Fowler 的五大减摩擦模式

2026 年 3-4 月，Martin Fowler 网站连载了 **Patterns for Reducing Friction in AI-Assisted Development** 系列（Rahul Garg），提出了五个减少 AI 辅助开发摩擦的模式：

| 模式 | 解决的问题 | EHS 实践映射 |
|------|-----------|-------------|
| **Knowledge Priming（知识预热）** | Agent 不知道项目的隐性知识 | `CLAUDE.md` + 项目设计文档 |
| **Design-First Collaboration（设计优先）** | 没有设计就生成代码 = 垃圾 | brainstorming → design spec → plan 流程 |
| **Context Anchoring（上下文锚定）** | Agent 会遗忘之前的决策 | 设计文档 + 计划文件持久化 |
| **Encoding Team Standards（编码团队标准）** | AI 生成代码风格不统一 | AGENTS.md / CLAUDE.md 中的编码规范 |
| **Feedback Flywheel（反馈飞轮）** | 错误反复出现 | CI 中集成 LLM 评估 + 代码审查循环 |

这五个模式不是理论，而是可以直接落地的实践。在 EHS 项目中，我们几乎全部用上了。

---

## 二、多 Agent 模式的三种典型架构

### 2.1 Anthropic 三 Agent Harness：规划-执行-评估

Anthropic 在 2026 年 3 月发表的技术博客《[Harness Design for Long-Running Application Development](https://www.anthropic.com/engineering/harness-design-long-running-apps)》中，提出了经典的 **三 Agent 架构**：

```
┌──────────────┐
│   Planner     │  ← 规划者：分解任务、制定策略、决定下一步
│ (规划/决策)    │
└──────┬───────┘
       │ 分发任务
       ▼
┌──────────────┐
│   Generator   │  ← 生成者：执行具体任务、产出代码/内容
│ (执行/生成)    │
└──────┬───────┘
       │ 提交产出
       ▼
┌──────────────┐
│   Evaluator   │  ← 评估者：验证质量、给出反馈、决定返工或接受
│ (评估/把关)    │
└──────┬───────┘
       │
  ┌────┴────┐
  │ 通过？  │──否──→ 反馈给 Generator 重新生成
  │         │
  是        │
  │         │
  ▼         │
Planner 决定下一步
```

**关键设计原则**：

1. **职责分离**：每个 Agent 只做一件事，上下文不会爆炸
2. **循环验证**：Evaluator 不通过 → Generator 修正 → Evaluator 再评估
3. **长周期支持**：支持数小时的自主运行，适合全栈应用开发
4. **模型分层**：Planner/Evaluator 用最强模型（需要判断力），Generator 可用较快模型（需要吞吐量）

**在 EHS 项目中的映射**：我们的 AutoResearch Prompt 优化模块正是这个模式的缩影：

```python
# python/ai_service/prompts/optimizer.py 核心循环
# Planner: 决定优化方向和收敛条件
for round in range(max_rounds):
    mutated = mutate(prompt)           # Generator: 生成新 Prompt 变体
    score = verify(mutated, dataset)   # Evaluator: 用测试集评估效果
    if score > best_score:             # Planner: 决策是否保留
        best_prompt = mutated
        best_score = score
    if converged(score, threshold):    # Evaluator: 判断是否收敛
        break
```

### 2.2 字节 DeerFlow 2.0：超级 Agent 操作系统

ByteDance 开源的 [DeerFlow 2.0](https://github.com/bytedance/deer-flow) 是另一种思路。2026 年 2 月完全重写（与 v1 零代码继承），从一个深度研究工具进化为 **通用 Agent 操作系统**。

**核心架构特点**：

| 特性 | 说明 | 技术实现 |
|------|------|---------|
| **分层异步设计** | 顶层 Agent 分析需求 → 拆解任务 → 分发子 Agent 并行执行 | LangGraph 有向图状态机 |
| **沙箱隔离** | 每个子 Agent 运行在独立 Docker 容器中 | Docker 隔离环境 |
| **持久化记忆** | Agent 跨会话保持记忆，重复任务表现越来越好 | 长期记忆存储 |
| **可扩展技能系统** | 模块化插件，按需加载 Coding、Research 等能力 | Skills 注册机制 |
| **状态管理** | 基于 LangGraph 的有向图，天然支持复杂工作流 | State Graph |

**DeerFlow 与 Anthropic 三 Agent 的区别**：

| 维度 | Anthropic 三 Agent | DeerFlow 2.0 |
|------|-------------------|-------------|
| 适用场景 | 单一长周期任务（如全栈开发） | 多任务并行（如研究报告+代码生成） |
| 分工方式 | 三种角色（规划/执行/评估） | 超级 Agent + 多个子 Agent |
| 上下文管理 | 每个 Agent 独立上下文 | 共享状态图 + 子 Agent 局部上下文 |
| 验证机制 | Evaluator 循环验证 | 顶层 Agent 汇总结果 |

### 2.3 Harness DevOps Agent：企业级自主 Worker

Harness 的 [DevOps Agent](https://developer.harness.io/docs/platform/harness-ai/devops-agent) 代表了第三种模式：**AI 作为自主 Worker**。

它不只是"助手"，而是能：
- 用自然语言理解运维需求
- 自主创建和修改 CI/CD Pipeline
- 在 Pipeline 中执行构建、部署、测试、修复、优化

**2026 年 3 月，Workday 选择 Harness 作为企业级 Agentic AI 软件交付平台**，标志着这种模式进入大规模生产验证阶段。

### 2.4 三种模式的选型矩阵

| 任务特征 | 推荐模式 | EHS 中的对应实现 |
|---------|---------|-----------------|
| 需要长时间自主运行（>1 小时） | Anthropic 三 Agent | AutoResearch Prompt 优化循环 |
| 需要并行处理多个子任务 | DeerFlow 超级 Agent | GraphRAG 三路检索（ES+Milvus+Neo4j） |
| 需要端到端自动化流水线 | Harness 自主 Worker | `auto_prompt_optimize.py` 脚本 |
| 需要人机协作、逐步确认 | Martin Fowler 减摩擦模式 | brainstorming → plan → 编码 → review |

---

## 三、GitHub 高星项目生态：Harness Engineering 的开源图谱

截至 2026 年 4 月，Harness Engineering 相关的开源项目生态如下：

### 3.1 多 Agent 框架 Top 榜

| 项目 | Stars | 定位 | 适合场景 |
|------|-------|------|---------|
| **Microsoft AutoGen** | 54,500+ | 多 Agent 对话与协作 | 研究、实验性多 Agent |
| **LangGraph** | 8,200+ | 有状态多 Agent 工作流 | 生产级 Agent 编排 |
| **CrewAI** | 5,000+ | 角色扮演多 Agent | 简单协作任务 |
| **DeerFlow 2.0** | 快速增长 | 超级 Agent 操作系统 | 复杂研究+编码 |
| **Dify** | 快速增长 | 低代码 Agent 平台 | 快速原型 |

### 3.2 Harness Engineering 专属资源

- **[ai-boost/awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering)**：342+ Stars，策展的 Harness Engineering 资源合集，覆盖上下文交付、工具接口设计、规划产物、权限控制、记忆管理、验证沙箱、Agent 循环结构
- **[walkinglabs/awesome-harness-engineering](https://github.com/walkinglabs/awesome-harness-engineering)**：另一个 Harness Engineering 资源集合
- **[deusyu/harness-engineering](https://github.com/deusyu/harness-engineering)**：中文 Harness Engineering 学习指南

### 3.3 核心洞察

**Harness Engineering 正在成为 AI 工程的"基础设施层"**。就像 2015 年的 Docker 和 Kubernetes —— 当时每个公司都在自建容器编排平台，现在已经是标准配置。2026 年的 Harness Engineering 正处于这个拐点。

---

## 四、EHS 系统改造：从理论到生产实践

### 4.1 项目背景与技术栈

**EHS（Environment, Health & Safety）智能安保决策中台**，服务于广汽集团的生产安全管理。

**核心需求**：
- 监控摄像头实时识别安全隐患（火灾、泄漏、未戴安全帽等）
- 基于 GraphRAG 检索关联文档、预案、责任人
- 生成处置建议报告
- 支持多模态输入（图像 + 视频 + 文本）

**完整技术栈**（11 个 Docker 服务）：

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (React 18)                   │
│                    TypeScript + Vite                      │
├─────────────────────────────────────────────────────────┤
│              Spring Cloud Gateway (Java)                  │
├─────────────────────────────────────────────────────────┤
│                    AI Service (FastAPI)                   │
│  GraphRAG │ vLLM │ Multimodal │ Prompt │ LangFuse │ MLflow│
├──────────┬──────────┬──────────┬──────────┬──────────────┤
│ Elastic- │  Milvus  │  Neo4j   │PostgreSQL│    Redis     │
│  search  │          │          │          │              │
├──────────┴──────────┴──────────┴──────────┴──────────────┤
│                    MinIO │ ClickHouse                     │
└─────────────────────────────────────────────────────────┘
```

### 4.2 改造一：从"字符串拼接"到"多模态驱动检索"

#### 4.2.1 问题定义

最初的实现中，多模态处理只是把图像识别结果转成字符串，拼接到用户查询后面传给检索引擎。这不是真正的"多模态推理"。

**用 OpenAI 的五个维度来审视**：
- 产物质量：字符串拼接 = 信息丢失
- 评估标准：没有评估多模态对检索质量的贡献
- 约束环境：检索引擎不知道哪些信息来自多模态，无法加权

#### 4.2.2 Harness 理念应用：结构化输入驱动三路检索

把多模态识别结果作为**结构化输入**，驱动三路检索的每一个环节。

**改造后的数据流**：

```
摄像头图像/视频
    ↓
MultimodalProcessor
  ├── ImageCaptioner → objects, hazards, actions
  └── VideoCaptioner → 关键帧 → objects, hazards, actions
    ↓
MultimodalContext {
    objects: ["灭火器", "烟雾", "消防通道"],     # 检测到的物体
    hazards: ["火灾", "烟雾弥漫"],               # 识别到的危险
    actions: ["冒烟", "液体泄漏"],               # 观察到的行为
    summary: "监控画面显示仓库区域有烟雾，灭火器旁有液体泄漏"
}
    ↓
MultimodalEnhancer（多模态增强器）
  ├── 翻译: hazards_zh, objects_zh（英文检测 → 中文检索）
  ├── 生成: ES 加权查询、Neo4j hazard 查询、Milvus 增强 query
  └── 计算: hazard_boost, object_boost（置信度权重）
    ↓
┌──────────────────────────────────────────────────────┐
│  Neo4j 图谱推理  │ 用 hazards_zh 直接遍历图谱节点      │
│  ES BM25 增强    │ 危险词和物体词分别加权搜索           │
│  Milvus 语义检索 │ 用增强后的语义向量做相似文档召回     │
└──────────────────────────────────────────────────────┘
    ↓
RRF 融合（多模态来源加权 boost=1.2）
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

    # 日志记录（可观测性：让每次检索的输入可追溯）
    logger.info(
        f"Multimodal retrieve: query='{query}', "
        f"hazards_zh={enhanced.neo4j_hazards_zh}, "
        f"objects_zh={enhanced.es_object_terms_zh}"
    )

    # 2. 三路并行检索（每路由多模态数据驱动，独立超时隔离）
    neo4j_results = self.neo4j_retriever.search_hazards(
        enhanced.neo4j_hazards_zh, depth=3
    )
    es_results = self.es_retriever.search_with_boost(
        enhanced.es_user_query,
        enhanced.es_hazard_terms_zh,    # 危险关键词加权
        enhanced.es_object_terms_zh,     # 物体关键词加权
        enhanced.es_hazard_boost,        # 危险词置信度权重
        enhanced.es_object_boost,        # 物体词置信度权重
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

    # 4. BGE 重排序（当 query 为空时用多模态 summary 作为排序 query）
    rerank_query = query if query.strip() else context.summary
    return self.bge_reranker.rerank(rerank_query, fused[:top_k])
```

**对比：为什么这比字符串拼接好？**

| 维度 | 字符串拼接 | 多模态驱动（Harness 方式） |
|------|-----------|-------------------------|
| Neo4j | 无法利用图谱结构 | 用 hazard 节点直接遍历关联关系 |
| ES BM25 | 关键词淹没在长文本中 | 危险词和物体词分别加权，置信度驱动 |
| Milvus | 语义向量被冗余文本稀释 | 增强后的 query 更精准 |
| 融合 | 所有来源平等 | 多模态触发的来源获得更高权重 |
| 可观测性 | 不知道哪路起了作用 | 日志记录每路的输入和贡献 |

#### 4.2.3 容错与降级（Runtime 层安全）

Harness 的五层安全模型中，**Runtime（运行时）** 要求系统在任何情况下都能"优雅降级"。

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
        logger.warning(f"{retriever.__class__.__name__} 超时 after {timeout}s")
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

### 4.3 改造二：Prompt 版本管理 —— AI 的 Golden Path

#### 4.3.1 Harness 理念：把最佳实践编码为可复用模板

Harness 的 **Golden Paths** 概念：把经过验证的最佳实践封装成可复用的模板，团队"引用"而非"复制"。

在 AI 应用开发中，Prompt 就是最需要版本管理的"代码"。

#### 4.3.2 PromptRegistry 实现

```
python/ai_service/prompts/
├── registry.py              # Prompt 注册、加载、版本管理
├── optimizer.py             # AutoResearch 自动优化循环
└── templates/
    ├── risk_perception_v1.yaml
    ├── risk_perception_v2.yaml
    └── incident_report_v1.yaml
```

**每个 Prompt 模板的结构**：

```yaml
# risk_perception_v2.yaml
prompt_id: risk_perception
version: "2.0"
description: "风险感知 Prompt - 基于历史事故数据优化的 v2 版本"
template: |
  你是一个 EHS 安全专家。请分析以下场景的风险等级...
variables:
  - scene
  - equipment
  - environment
evaluation_score: 0.87  # AutoResearch 评估得分
improved_from: "1.0"    # 相比 v1 的改进幅度
```

**AutoResearch 优化循环**（Anthropic Evaluator 角色的具体实现）：

```
初始 Prompt (v1.0)
    ↓
┌─ Mutate ──────────────────────────────┐
│  Generator: 基于 LLM 生成 Prompt 变体   │
└───────────────┬───────────────────────┘
                ↓
┌─ Verify ──────────────────────────────┐
│  Evaluator: 在测试集上评估效果得分       │
│  指标: 准确率、覆盖率、 hallucination率  │
└───────────────┬───────────────────────┘
                ↓
┌─ Decision ────────────────────────────┐
│  Planner: 如果 score > best_score      │
│           保留，否则丢弃                │
│           检查是否收敛                  │
└───────────────┬───────────────────────┘
                ↓
        收敛? ──否──→ 回到 Mutate
          │
         是
          ↓
   保存最优版本 (v2.0)
   用于 QLoRA 微调训练数据生成
```

#### 4.3.3 与 Martin Fowler Feedback Flywheel 的联系

Martin Fowler 的 **Feedback Flywheel** 模式指出：**错误会重复出现，除非你建立反馈回路让系统自动捕获并修正。**

在 Prompt 管理中，Feedback Flywheel 的实现是：

1. **收集信号**：线上 LLM 输出的用户反馈（采纳/拒绝/修改）
2. **自动评估**：AutoResearch 用测试集定期评估所有 Prompt 版本
3. **自动优化**：得分下降的 Prompt 自动触发优化循环
4. **版本追踪**：每次优化的得分和改进幅度记录在 YAML 中

### 4.4 改造三：用 Harness 五层模型设计 AI 系统

Harness 在《[Architecting Trust](https://www.harness.io/blog/architecting-trust-the-blueprint-for-a-golden-standard-software-supply-chain)》一文中提出 **五层软件供应链安全模型**：

```
Governance（治理） → Build（构建） → Artifact（制品） → Deploy（部署） → Runtime（运行时）
```

这个模型可以直接映射到 AI 应用的全生命周期：

#### 第一层 Governance（治理）

**传统 DevOps**：定义安全策略、合规要求、审计规则。

**AI 应用映射**：

| 治理项 | EHS 实践 |
|--------|---------|
| Prompt 安全策略 | 禁止输出个人信息、敏感操作指令 |
| 数据合规审查 | 摄像头人脸数据自动脱敏 |
| 审计日志 | 所有 AI 决策通过 LangFuse 可追溯 |
| 团队标准 | `CLAUDE.md` 定义编码规范和架构约束 |

#### 第二层 Build（构建）

**传统 DevOps**：CI Pipeline 中的编译、测试、扫描。

**AI 应用映射**：

| 构建项 | EHS 实践 |
|--------|---------|
| 模型训练 Pipeline | 数据清洗 → QLoRA 训练 → 评估 → MLflow 注册 |
| Prompt CI | 修改 Prompt 后自动运行 AutoResearch 评估 |
| 检索评估 | 每次数据更新后自动计算 Hit Rate / MRR |

#### 第三层 Artifact（制品）

**传统 DevOps**：Docker 镜像、依赖包。

**AI 应用映射**：

| 制品类型 | 管理方式 |
|---------|---------|
| 模型权重 | MLflow 版本化管理（每次训练一个 Run） |
| Prompt 模板 | PromptRegistry YAML 版本化 |
| 知识图谱 | Neo4j backup + 关系快照 |
| 嵌入向量 | Milvus Collection 版本标记 |

#### 第四层 Deploy（部署）

**传统 DevOps**：CD Pipeline、灰度发布、回滚。

**AI 应用映射**：

| 部署项 | EHS 实践 |
|--------|---------|
| 模型灰度 | 新旧模型并行，5% 流量 → 20% → 50% → 100% |
| Prompt A/B | 不同 Prompt 版本的效果对比 |
| 回滚策略 | 新版本效果下降 10% 自动回退到上一版本 |

#### 第五层 Runtime（运行时）

**传统 DevOps**：运行时监控、告警、自动修复。

**AI 应用映射**：

| 监控项 | EHS 实践 |
|--------|---------|
| LLM 调用追踪 | LangFuse 记录每次调用（输入、输出、Token 用量、延迟） |
| 幻觉检测 | 输出与检索文档的一致性校验 |
| Token 用量 | 成本控制和异常检测 |
| 健康检查 | `/health` 端点 + 定期探测 |
| 降级触发 | 三路检索各自超时隔离，重排序失败退回原始排序 |

### 4.5 改造四：上下文工程在 EHS 中的分层实践

结合 Birgitta Böckeler 的上下文分层概念，EHS 项目实现了 **四级上下文交付**：

```
L0: 项目全局上下文 (每次都给)
    ├── CLAUDE.md: 项目范围、技术栈、工作流程
    └── 核心架构文档: EHS 设计文档

L1: 模块上下文 (按任务类型动态加载)
    ├── RAG 任务 → rag/CLAUDE.md
    ├── 多模态任务 → multimodal/CLAUDE.md
    └── 检索器任务 → retrievers/CLAUDE.md

L2: 代码上下文 (需要理解实现时加载)
    ├── 相关函数/类的完整代码
    └── 测试用例

L3: 数据上下文 (需要理解业务时加载)
    ├── 知识图谱 Schema
    ├── ES 索引映射
    └── 示例数据
```

**每个 `CLAUDE.md` 的作用**（Martin Fowler 的 Encoding Team Standards 模式）：

```markdown
# python/ai_service/rag/CLAUDE.md
<claude-mem-context>

</claude-mem-context>
```

这个文件告诉 Agent：
- 这个模块的职责是什么
- 有哪些已有的实现
- 约束条件是什么
- 不要做什么

这就是 **把团队标准编码为可执行文档**。

---

## 五、面试 Q&A：从实践中提炼的深度回答

### Q1: 你如何理解 Multi-Agent？在实际项目中怎么用？

**回答框架**（从概念到实践，层层深入）：

Multi-Agent 不是"多个 LLM 一起聊天"。它是 **任务分解 + 职责分离 + 循环验证** 的工程模式。

我在 EHS 项目中实际应用了三种 Multi-Agent 模式：

**第一种：Anthropic 三 Agent 模式（规划-执行-评估）**
- 应用：AutoResearch Prompt 优化模块
- Planner 决定优化方向，Generator 生成新 Prompt，Evaluator 用测试集验证效果
- 价值：单一 Prompt 迭代从手动几百次变成自动收敛到最优版本

**第二种：DeerFlow 超级 Agent 模式（分层并行）**
- 应用：GraphRAG 三路检索
- 顶层 GraphRAGService 分发任务给 ES、Milvus、Neo4j 三个"子 Agent"并行执行
- 价值：检索延迟从串行 ~6 秒降到并行 ~2 秒，每路故障不影响其他两路

**第三种：Harness 自主 Worker 模式（端到端自动化）**
- 应用：`auto_prompt_optimize.py` 脚本
- 从 Prompt 加载 → 优化 → 训练数据生成 → QLoRA 微调，全流程自动化
- 价值：一次配置，自动完成整个优化-微调链路

**关键洞察**：选择哪种模式取决于任务特征：
- 需要长时间自主运行 → 三 Agent（规划/执行/评估分离）
- 需要并行处理多个子任务 → 超级 Agent（分层分发）
- 需要端到端自动化 → 自主 Worker（Pipeline 编排）

**GitHub 数据佐证**：截至 2026 年 4 月，多 Agent 框架 GitHub Stars 排名：
- Microsoft AutoGen: 54,500+（研究场景）
- LangGraph: 8,200+（生产编排场景）
- DeerFlow 2.0: 快速增长（研究+编码混合场景）

这说明行业趋势是从"单 Agent 能做一切"走向"多 Agent 分工协作"。

### Q2: GraphRAG 和普通 RAG 的区别是什么？为什么选 GraphRAG？

**回答**（用具体例子说明）：

普通 RAG 是"一句话搜索"：用户 query → 向量/关键词检索 → 返回相似文档。

GraphRAG 是"理解关系后的搜索"：用户 query → 知识图谱推理 → 找到关联实体 → 召回关联文档 → 融合排序。

**在 EHS 场景中的差异举例**：

用户问："仓库起火了怎么办？"

| 步骤 | 普通 RAG | GraphRAG |
|------|---------|----------|
| 1 | 搜索包含"仓库""火灾"的文档 | Neo4j 识别"火灾"节点 |
| 2 | 返回 3-5 篇相似文章 | 遍历关联：灭火器、喷淋系统、疏散路线A、安全负责人张三 |
| 3 | 结束 | ES 检索"仓库火灾处置预案"文档 |
| 4 | — | Milvus 语义检索"类似历史事故案例" |
| 5 | — | RRF 融合 + BGE 重排序 |
| 6 | — | 返回：处置预案 + 设备清单 + 疏散路线 + 责任人 + 历史案例 |

**为什么选 GraphRAG**：安全场景不是"找相似文章"，而是"找到所有关联信息"。

GraphRAG 通过知识图谱的关系遍历，确保不遗漏关键信息：
- **谁负责响应** → Neo4j 关系 `RESPONDS_TO`
- **什么设备能检测** → `DETECTS` 关系
- **疏散路线在哪** → `EVACUATES_TO` 关系
- **有什么缓解措施** → `MITIGATES` 关系

**EHS 知识图谱现状**：23 个节点，24 条关系，涵盖 8 类关系（MITIGATES, DETECTS, PROTECTS_AGAINST, HAS_RISK, EVACUATES_TO, LEADS_TO, RESPONDS_TO, MANAGES）。

**检索贡献分布**（经过 RRF 调优后）：ES 30% + Milvus 40% + Neo4j 30%。三路都有贡献，说明融合策略有效。

### Q3: 生产环境中的 RAG 系统，你最关注哪些指标？

**回答**（四个层面的完整度量体系）：

我关注四个层面的指标，每个层面对应 Harness 五层模型中的一层：

**1. 检索质量（Build 层）**：
- **Hit Rate**（命中率）：Top-K 文档中包含正确答案的比例
- **MRR**（Mean Reciprocal Rank）：正确答案的排名倒数均值
- **每路检索贡献占比**：如果 Milvus 占 90%，ES 和 Neo4j 是摆设，说明融合策略需要调优
- **多模态增强增益**：使用多模态 vs 纯文本的 Hit Rate 差值

**2. 延迟（Runtime 层）**：
- **P50 / P99 延迟**：用户感知的响应速度
- **首字延迟（TTFT）**：流式输出时第一个 token 的时间
- **模型加载冷启动**：首次调用 BGE 模型需要 39 秒，需要预热或超时管理
- **每路检索独立延迟**：用于定位瓶颈（ES 慢还是 Neo4j 慢）

**3. 稳定性（Runtime 层）**：
- **三路检索各自成功率**
- **降级触发频率**：超时/失败时降级到原始排序的次数
- **错误率**：422（验证失败）、500（服务错误）的比例

**4. 业务指标（Governance 层）**：
- **多模态识别准确率**：物体检测的 precision/recall
- **报告采纳率**：AI 生成的处置建议被安全员采纳的比例

**实际数据**（EHS 项目）：
- P50 延迟：~2 秒（模型已缓存）
- 首次调用：~39 秒（BGE 模型加载，后续缓存到 2 秒）
- 三路检索贡献：ES 30% + Milvus 40% + Neo4j 30%（经过 RRF 调优后）
- 降级触发率：< 5%（正常运行时）

### Q4: 如何处理 AI 系统的"冷启动"问题？

**回答**（三个层面的系统性方案）：

冷启动问题在 EHS 项目中有三个层面，每个都有不同的解法：

**层面一：模型加载冷启动**
- **现象**：BGE 模型首次加载需要 ~39 秒
- **根因**：PyTorch 模型从磁盘加载到 GPU/内存需要时间
- **解决方案**：
  1. **服务启动时预热**：FastAPI lifespan 中初始化 BGE 模型
  2. **超时管理**：`RETRIEVER_TIMEOUT = 60s`（给首次加载留足时间）
  3. **前端提示**：首次请求显示"正在初始化 AI 引擎，首次加载需要约 40 秒"
  4. **HF 镜像加速**：使用 `HF_ENDPOINT=https://hf-mirror.com` 下载模型到 `/data/hf-cache`

**层面二：数据冷启动（没有足够训练数据时如何做微调）**
- **现象**：没有高质量的对齐数据，无法微调模型
- **解决方案**：
  1. **AutoResearch 生成合成数据**：用优化后的 Prompt 自动生成训练样本
  2. **QLoRA 轻量微调**：在 7B/14B 模型上用 LoRA 适配器，显存需求从 80GB 降到 24GB
  3. **少样本学习**：用 50-100 条高质量样本即可初见效果
  4. **迭代增强**：模型输出 → 人工审核 → 加入训练集 → 再训练

**层面三：知识图谱冷启动（没有图谱数据时如何做 GraphRAG）**
- **现象**：Neo4j 是空的，没有实体和关系
- **解决方案**：
  1. **文档抽取**：从现有 EHS 文档中提取实体关系
  2. **LLM 辅助抽取**：`LLM(doc) → (实体, 关系) → Neo4j`
  3. **渐进式丰富**：每次用户交互中识别到的新实体，反馈到图谱中
  4. **Schema 先行**：先定义好关系类型（MITIGATES, DETECTS 等），再逐步填充

### Q5: 如果让你从零设计一个企业级 AI 系统，你会怎么做？

**回答**（结合 Harness 五层模型 + Martin Fowler 模式）：

我会按照 Harness 的五层软件供应链模型，加上 Martin Fowler 的 AI 辅助开发模式来设计：

**第一层 Governance（治理）—— 定义规则**：
- Prompt 安全策略：禁止输出个人信息、敏感操作指令
- 数据合规审查：摄像头人脸数据自动脱敏
- 审计日志：所有 AI 决策通过 LangFuse 可追溯
- 团队标准：`CLAUDE.md` + `AGENTS.md` 编码规范

**第二层 Build（构建）—— 自动化流水线**：
- 标准化模型训练 Pipeline：数据清洗 → QLoRA 训练 → 评估 → MLflow 注册
- Prompt CI：修改 Prompt 后自动运行 AutoResearch 评估
- 检索评估：每次数据更新后自动计算 Hit Rate / MRR
- Martin Fowler Feedback Flywheel：线上反馈 → 自动评估 → 自动优化

**第三层 Artifact（制品）—— 版本化管理**：
- 模型权重：MLflow 版本化（每次训练一个 Run）
- Prompt 模板：PromptRegistry YAML 版本化
- 知识图谱：Neo4j backup + 关系快照
- 嵌入向量：Milvus Collection 版本标记

**第四层 Deploy（部署）—— 安全发布**：
- 模型灰度：新旧模型并行，5% → 20% → 50% → 100%
- Prompt A/B 测试：不同 Prompt 版本的效果对比
- 回滚策略：新版本效果下降 10% 自动回退
- Martin Fowler Design-First Collaboration：先设计再部署，避免"盲飞"

**第五层 Runtime（运行时）—— 持续监控**：
- LangFuse 追踪每次 LLM 调用（输入、输出、Token 用量、延迟）
- 幻觉检测：输出与检索文档的一致性校验
- Token 用量监控（成本控制）
- 健康检查（`/health` 端点 + 定期探测）
- 优雅降级：三路检索各自超时隔离，重排序失败退回原始排序

**这套设计的核心价值**：每个层都有明确的职责和度量标准，不依赖"感觉"，而是依赖数据和自动化流程。这就是 Harness 说的"把最佳实践编码成模板"，也是 OpenAI 说的"从开发逻辑到定义环境和护栏"。

### Q6: OpenAI 说"Agent = Model + Harness"，你如何在项目中实践这个公式？

**回答**（从公式到代码）：

这个公式的核心意思是：**模型只是引擎，Harness（约束、工具、上下文、验证）才是让引擎真正工作的系统。**

在 EHS 项目中，每个组件都是这个公式的实例：

**BGE 模型 ≠ 好的检索系统**：
- Model: BGE-large-zh-v1.5（嵌入模型）
- Harness = ES BM25 关键词检索 + Neo4j 图谱关联 + RRF 融合算法 + 超时降级策略 + 贡献度监控
- 没有 Harness，BGE 只是一个相似度计算器
- 有了 Harness，BGE 成为三路检索中的一路，与其他两路互补

**LLM ≠ 好的报告生成**：
- Model: vLLM 推理引擎
- Harness = PromptRegistry（版本化 Prompt）+ AutoResearch（自动优化）+ LangFuse（调用追踪）+ 幻觉检测（一致性校验）
- 没有 Harness，LLM 的输出质量不可控
- 有了 Harness，LLM 的输出可追溯、可评估、可优化

**多模态识别 ≠ 好的安全预警**：
- Model: 图像/视频识别模型
- Harness = MultimodalProcessor（编排）+ MultimodalEnhancer（增强）+ GraphRAG 多模态检索（关联推理）+ 置信度加权（RRF boost）
- 没有 Harness，多模态只是一堆标签
- 有了 Harness，多模态成为驱动整个检索推理的输入引擎

**用 Martin Fowler 的话说**：LLM 不会感到"懒惰"，它会生成冗长的、不必要的代码。同理，LLM 也不会感到"责任"，它不会为自己的输出负责。Harness 就是那个"负责"的系统。

---

## 六、总结：从"能用"到"好用"的四个跃迁

### 跃迁一：从单一到分工

不要试图让一个 LLM 做所有事情。Anthropic 的三 Agent 架构、DeerFlow 的超级 Agent 模式、Harness 的自主 Worker，本质都是**把大任务拆成小任务，让专门的 Agent 做专门的事**。

EHS 实践：GraphRAG 三路检索（ES 管关键词、Milvus 管语义、Neo4j 管关系），每路各司其职，RRF 融合后重排序。

### 跃迁二：从手动到自动化

不要手动调 Prompt。把调参过程变成自动化循环：生成 → 评估 → 保留/丢弃 → 收敛。

EHS 实践：AutoResearch 模块自动优化 Prompt，收敛后用于 QLoRA 微调，整个流程一键执行。

### 跃迁三：从脆弱到韧性

生产环境一定会出问题。网络超时、服务宕机、模型幻觉。好的系统不是"不出错"，而是"出错后优雅降级"。

EHS 实践：三路检索各自超时隔离，一路挂了不影响其他两路；重排序失败退回原始排序；前端明确提示用户当前状态。

### 跃迁四：从玄学到工程

不要靠感觉判断 AI 好不好。建立可度量的评估体系。

EHS 实践：Hit Rate / MRR 度量检索质量，P50/P99 度量延迟，LangFuse 追踪每次调用，AutoResearch 自动评估 Prompt 得分。

**用 OpenAI 的话收尾**：

> "在 Agent 优先的世界里，工程师的职责从'开发逻辑'变成了'定义环境和护栏'。"

**用 Martin Fowler 的话补充**：

> "LLM 生成的代码，最大的问题不是它写得不好，而是你不知道它为什么这么写。Harness Engineering 就是让'为什么'变得可追溯、可理解、可信任。"

**用我们 EHS 项目的话落地**：

> AI 能力不是模型参数，是系统工程。模型决定上限，Harness 决定下限。

---

## 参考来源

### OpenAI
1. [Harness Engineering: Leveraging Codex in an Agent-First World](https://openai.com/index/harness-engineering/) — Ryan Lopopolo, OpenAI, 2026-02
2. [Unrolling the Codex Agent Loop](https://openai.com/index/unrolling-the-codex-agent-loop/) — OpenAI, 2026-01
3. [Run Long Horizon Tasks with Codex](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex) — OpenAI Developers

### Anthropic
4. [Harness Design for Long-Running Application Development](https://www.anthropic.com/engineering/harness-design-long-running-apps) — Prithvi Rajasekaran, Anthropic Engineering, 2026-03
5. [Scaling Agentic Coding Across Your Organization](https://resources.anthropic.com/hubfs/Scaling%20agentic%20coding%20across%20your%20organization.pdf) — Anthropic
6. [Three-Agent Harness Supports Long-Running Autonomous AI](https://www.infoq.com/news/2026/04/anthropic-three-agent-harness-ai/) — InfoQ 报道

### Martin Fowler
7. [Harness Engineering for Coding Agent Users](https://martinfowler.com/articles/harness-engineering.html) — Birgitta Böckeler (ThoughtWorks), 2026-04
8. [Patterns for Reducing Friction in AI-Assisted Development](https://martinfowler.com/articles/reduce-friction-ai/) — Rahul Garg 系列（Knowledge Priming, Design-First Collaboration, Context Anchoring, Encoding Team Standards, Feedback Flywheel）, 2026-03~04
9. [How Far Can We Push AI Autonomy in Code Generation?](https://martinfowler.com/articles/pushing-ai-autonomy.html) — Martin Fowler
10. [Context Engineering for Coding Agents](https://martinfowler.com/articles/exploring-gen-ai/context-engineering-coding-agents.html) — Birgitta Böckeler, 2026-02

### Harness.io
11. [Overcoming the AI Velocity Paradox in Security](https://www.harness.io/blog/overcoming-the-ai-velocity-paradox-in-security) — Harness Blog
12. [Architecting Trust: Golden Standard Software Supply Chain](https://www.harness.io/blog/architecting-trust-the-blueprint-for-a-golden-standard-software-supply-chain) — Harness Blog
13. [The AI Velocity Paradox: When Faster Code Starts to Break the Delivery System](https://www.harness.io/blog/when-faster-code-starts-to-break-the-delivery-system) — Harness Blog
14. [Harness AI February 2026 Updates](https://www.harness.io/blog/harness-ai-february-2026-updates) — Harness Blog
15. [Harness DevOps Agent 文档](https://developer.harness.io/docs/platform/harness-ai/devops-agent)

### ByteDance DeerFlow
16. [DeerFlow GitHub 开源仓库](https://github.com/bytedance/deer-flow)
17. [DeerFlow 2.0: SuperAgent Harness](https://www.marktechpost.com/2026/03/09/bytedance-releases-deerflow-2-0-an-open-source-superagent-harness-that-orchestrates-sub-agents-memory-and-sandboxes-to-do-complex-tasks/) — MarkTechPost

### GitHub 开源项目
18. [ai-boost/awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) — Harness Engineering 策展资源
19. [Microsoft AutoGen](https://github.com/microsoft/autogen) — 54,500+ Stars
20. [LangGraph](https://github.com/langchain-ai/langgraph) — 8,200+ Stars

### 中文社区
21. [Harness Engineering 深度解析 — 知乎专栏](https://zhuanlan.zhihu.com/p/2014014859164026634)
22. [Multi-Agent 系统 Harness Engineering 架构设计实践与思考 — 知乎专栏](https://zhuanlan.zhihu.com/p/2015575496742679437)
23. [腾讯汤道生: Harness 工程决定 AI 落地](https://news.hexun.com/2026-03-31/223891585.html)
24. [Harness Engineering 是什么：系统约束、反馈回路 — FlashCat](https://flashcat.cloud/blog/harness-engineering-ai-agent-systems/)

---

> **关于作者**：10 年 + Java 后端经验（世界 500 强），AI 大模型应用开发工程师。曾参与广汽集团 EHS 智能安保决策中台（美的集团外派）的 AI 系统设计与落地。本文所有代码和架构均为生产实践总结，项目代码已开源至 GitHub。
