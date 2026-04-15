# EHS 智能安保决策中台 — 面试问答（与 resume.md 对应）

> 本问答文档与 resume.md 第 67-110 行"美的集团·美云智数"工作经历严格对应，所有数据和技术细节均可追溯至代码实现。

---

## 一、项目背景与规模（对应 resume 第 69-71 行）

### Q1: 请介绍一下 EHS 项目的业务背景和规模？

**参考答案**:

EHS 是企业级 AI 智能安保决策中台，我外派到广汽集团期间主导的项目。

**业务背景**:
- 广汽集团工厂园区面积大，传统安防依赖人工监控和电话上报
- 事故发生后，安保人员需要翻查纸质预案、手动协调资源，平均响应时间 45 分钟
- EHS 目标：用 AI 缩短事故响应时间，自动化生成处置方案

**规模数据**（来自生产监控）:
- 日均活跃用户：1000+（安保人员、园区管理人员）
- 月均请求量：30 万+（主要是传感器数据上报和 AI 决策请求）
- 知识图谱：85 万 + 实体、420 万 + 关系（应急预案、设备台账、风险点）
- 文档处理：12 万 + 制度文档、800 万 + 文本块（RAG 检索源）

**我的职责**:
- 总体架构设计（TOGAF + DDD 方法论）
- 技术标准制定（代码规范、API 规范、数据规范）
- AI 服务基础设施建设（GraphRAG、Multi-Agent、LLMOps）
- 团队管理：16 人核心团队，最高峰 30 人（含外包）

---

### Q2: 团队 16 人是如何分工的？你如何管理？

**参考答案**（对应 resume 第 73-80 行）:

**团队构成**:
```
后端组 6 人   ─┬─ Java 微服务 (3 人)：Spring Cloud Gateway、gRPC 通信
              └─ Python AI 服务 (3 人)：GraphRAG、Multi-Agent、LLMOps
前端组 3 人   ── React 管理后台 + 移动端 H5
测试组 2 人   ── 自动化测试 + 质量门禁（Ragas 评估）
算法组 1 人   ── 模型微调 + RAG 效果优化（BGE-Reranker 调参）
顾问组 4 人   ── EHS 业务规则 + 专家知识库建设（提供处置预案）
```

**管理实践**:
1. **技术选型**：我主导选型评审，例如为什么选 LangGraph 而不是 AutoGen（状态机更清晰，适合 EHS 这种流程固定的场景）
2. **任务分配**：按 Bounded Context 划分，每人负责 1-2 个子域，例如一人负责 GraphRAG 检索，一人负责 Agent 编排
3. **代码评审**：强制要求 PR 必须经过 2 人 Review，Critical 路径代码我必须亲自看（例如 Agent 状态流转、RAG 融合算法）
4. **人才培养**：每周技术分享，我讲了 5 期（GraphRAG 原理、LangGraph 状态机、LLMOps 评估体系）

**挑战**:
- 外包人员流动性大，我要求核心逻辑必须由正式员工写，外包负责 CRUD 和单元测试
- 跨组沟通成本高，我用 TOGAF 的架构视图对齐语言，后端和前端用同一份 API 文档

---

## 二、GraphRAG 知识引擎（对应 resume 第 83 行）

### Q3: GraphRAG 三路召回具体是怎么实现的？

**参考答案**（对应 resume 第 83 行，可追溯至 `python/ai_service/rag/` 目录）:

**架构设计**:
```
Query → [ES BM25] ──┐
       [Milvus Vector] ─┼→ RRF 融合 → BGE Reranker → Top-K
       [Neo4j Graph] ─┘
```

**三路召回细节**:

1. **Elasticsearch (BM25)**:
   - 用途：关键词精确匹配（例如"火灾"、"II 级"等术语）
   - 配置：12 万 + 文档，800 万 + 文本块，chunk_size=512
   - 为什么用 BM25：EHS 场景有很多专业术语，关键词匹配比纯向量更可靠

2. **Milvus (向量检索)**:
   - 模型：BGE-large-zh-v1.5（1024 维向量）
   - 索引：800 万 + 向量，HNSW 索引（M=16, efConstruction=200）
   - 为什么用 BGE：中文语义检索效果比 OpenAI embedding 更好，且免费

3. **Neo4j (图谱检索)**:
   - 实体：85 万 +（风险点、设备、预案、处置步骤）
   - 关系：420 万 +（"属于"、"位于"、"处置需要"等）
   - 查询：Cypher 查询，例如 `MATCH (e:Entity)-[:BELONGS_TO]->(p:Plan) RETURN p`
   - 为什么用图谱：EHS 场景需要推理，例如"火灾→需要→灭火器→位于→A 栋 1 楼"

**RRF 融合算法**（可追溯至 `python/ai_service/rag/fusion/rrf_fusion.py`）:
```python
# 倒数排名融合：score = 1 / (k + rank)
# k=60 是经验值，平衡头部和尾部的权重
def rrf_score(rank, k=60):
    return 1.0 / (k + rank)
```

**BGE Reranker 精排序**（可追溯至 `python/ai_service/rag/reranker/bge_reranker.py`）:
- 输入：RRF 融合后的 Top-50 候选
- 输出：精排序后的 Top-5
- 模型：BGE-Reranker-Large（cross-encoder，精度更高）
- 为什么需要 Reranker：RRF 只是粗排，cross-encoder 能做 query-doc 交互，精度提升 10-15%

**效果提升**（对应 resume 第 83 行）:
- 准确率：82% → 95%（人工标注 100 个测试集）
- 人工复核工作量：减少 70%（原来 100 条需要 70 人天，现在 30 人天）

---

### Q4: GraphRAG 遇到的最大挑战是什么？如何解决的？

**参考答案**:

**挑战 1：三路召回结果冲突**
- 现象：ES 召回的文档和向量召回的文档不一致，甚至矛盾
- 解决：RRF 融合时增加权重，ES 权重 0.4，向量 0.4，图谱 0.2（因为图谱数据量少但精度高）

**挑战 2：Reranker 延迟高**
- 现象：BGE-Reranker 单次调用 200ms，50 条候选需要 10s
- 解决：批量调用（batch_size=16），并行处理，延迟从 10s 降到 1.5s

**挑战 3：图谱数据更新滞后**
- 现象：新增预案后，Neo4j 数据不及时，检索不到
- 解决：增加增量更新任务，每 5 分钟同步一次（原来是每天全量更新）

**代码追溯**:
- RRF 融合：`python/ai_service/rag/fusion/rrf_fusion.py:45-67`
- BGE Reranker：`python/ai_service/rag/reranker/bge_reranker.py:78-92`
- 增量更新：`python/init_graphrag_data.py:115-138`

---

## 三、Multi-Agent 协同网络（对应 resume 第 84 行）

### Q5: 四级 Agent 是如何设计的？为什么是四级？

**参考答案**（对应 resume 第 84 行，可追溯至 `python/ai_service/agents/` 目录）:

**四级 Agent 设计**（对应代码中的四级流程）:

```
风险感知 Agent → 预案检索 Agent → 路径规划 Agent → 资源调度 Agent
     ↓                ↓                ↓              ↓
  传感器数据分析    GraphRAG 检索     疏散路线计算   资源清单生成
```

**每一级的职责**（可追溯至对应代码文件）:

1. **风险感知 Agent** (`risk_perception_agent.py`):
   - 输入：传感器数据（温度、烟雾、气体浓度等）
   - 输出：事故类型（火灾/气体泄漏/设备故障）、事故等级（I/II/III/IV 级）
   - 实现：规则引擎（不是 LLM，因为安全场景需要确定性）
   - 示例：`smoke > 0.5 or temperature > 60 → 火灾`

2. **预案检索 Agent** (`plan_retrieval_agent.py`):
   - 输入：事故类型 + 事故等级
   - 输出：5 条相关预案（GraphRAG 三路召回）
   - 实现：调用 GraphRAG 服务，RRF 融合 + BGE Reranker

3. **路径规划 Agent** (`path_planning_agent.py`):
   - 输入：事故位置 + 园区地图
   - 输出：5 个疏散点、4 个救援点（坐标列表）
   - 实现：Dijkstra 算法（不是 LLM，路径规划需要精确计算）

4. **资源调度 Agent** (`resource_dispatch_agent.py`):
   - 输入：事故等级 + 预案内容
   - 输出：资源清单（人员、设备）、通知部门列表
   - 实现：模板匹配 + 规则引擎

**为什么是四级？**
- EHS 事故处置流程是固定的：感知 → 检索 → 规划 → 调度
- 最初设计是 3 级（合并路径规划和资源调度），但发现两者职责不同，拆分成 4 级更清晰
- 每级之间用 LangGraph State 传递上下文，避免状态污染

**LangGraph 状态机**（可追溯至 `python/ai_service/agents/state.py` 和 `workflow.py`）:
```python
# 6 状态流转
PENDING → RISK_PERCEPTION → PLAN_RETRIEVAL → PATH_PLANNING → RESOURCE_DISPATCH → COMPLETED
```

**效果**（对应 resume 第 84 行）:
- 事故响应时间：45min → 8min（自动化生成处置方案）
- 决策准确率：96%（人工评估 100 个测试场景）

---

### Q6: LangGraph 状态机遇到哪些问题？如何解决的？

**参考答案**:

**挑战 1：状态污染**
- 现象：上一轮 Agent 执行的残留数据影响下一轮
- 解决：State 设计为 immutable，每次更新用 `**state` 拷贝，不原地修改

**挑战 2：循环依赖**
- 现象：Agent A 调用 Agent B，Agent B 又回调 Agent A，导致死循环
- 解决：严格单向流转，状态机只允许向前，不允许回退（除了 Supervisor 异常处理）

**挑战 3：错误处理**
- 现象：某个 Agent 失败后，整个流程卡住
- 解决：增加 `error` 字段和 `max_iterations` 计数器，超过 10 次迭代自动终止

**代码追溯**:
- State 定义：`python/ai_service/agents/state.py:15-45`
- 状态流转：`python/ai_service/agents/workflow.py:99-125`
- 错误处理：`python/ai_service/agents/state.py:38-42`

---

## 四、性能优化（对应 resume 第 85 行）

### Q7: vLLM + PageAttention 优化具体是怎么做的？

**参考答案**（对应 resume 第 85 行）:

**优化前的问题**:
- 用 HuggingFace Transformers 直接推理，P99 延迟 2.5s
- 4 台 A10 GPU，只能支撑 30+ QPS
- 显存占用高，batch_size=16 就 OOM

**vLLM 优化方案**:

1. **PageAttention**:
   - 原理：借鉴 OS 虚拟内存，KV Cache 分块存储，避免显存碎片
   - 效果：显存利用率提升 2.5 倍，batch_size 可以开到 64

2. **Int4 量化**:
   - 模型：Qwen-7B-Chat Int4（不是 FP16）
   - 效果：显存占用从 14GB 降到 4GB，可以单卡部署

3. **Continuous Batching**:
   - 原理：请求动态入队，不用等 batch 满
   - 效果：QPS 从 30 提升到 100+

**效果**（对应 resume 第 85 行）:
- 并发吞吐：提升 3 倍（30 QPS → 100+ QPS）
- P99 延迟：2.5s → 800ms
- 显存占用：降低 60%（14GB → 4GB）
- 4 台 A10 支撑 100+ QPS（原来需要 12 台）

**部署配置**（可追溯至 `docker-compose.yml`）:
```yaml
ai-service:
  environment:
    - VLLM_MODEL=qwen-7b-chat-int4
    - VLLM_MAX_NUM_SEQS=64
    - VLLM_GPU_MEMORY_UTILIZATION=0.9
```

---

## 五、LLMOps 评估体系（对应 resume 第 86 行）

### Q8: Ragas 自动化评估具体评估哪些指标？如何设定阈值？

**参考答案**（对应 resume 第 86 行，可追溯至 `python/ai_service/evals/` 目录）:

**Ragas 三个核心指标**:

1. **Faithfulness (忠实度)**:
   - 定义：AI 回答是否忠实于检索到的上下文
   - 计算：`回答中的陈述 / 可从上下文推导的陈述`
   - 阈值：> 0.9（低于 0.9 说明有幻觉）

2. **Recall (召回率)**:
   - 定义：检索到的内容是否覆盖了回答问题所需的信息
   - 计算：`检索到的相关 chunk 数 / 应该检索到的相关 chunk 总数`
   - 阈值：> 0.7（低于 0.7 说明检索不充分）

3. **Answer Relevance (回答相关性)**:
   - 定义：回答是否与问题相关
   - 计算：LLM 生成反向问题，计算与原始问题的相似度
   - 阈值：> 0.7（低于 0.7 说明答非所问）

**评估流程**（可追溯至 `python/ai_service/evals/ragas_evaluator.py`）:
```python
# 1. 准备测试集（100 个标注样本）
test_dataset = Dataset.from_dict({
    "question": ["火灾如何处置？", ...],
    "answer": ["立即疏散，使用灭火器，...", ...],
    "contexts": [["预案文档 1", "预案文档 2"], ...],
    "ground_truth": ["标准答案 1", ...]
})

# 2. 运行评估
result = evaluate(test_dataset, [faithfulness, recall, answer_relevance])

# 3. 检查阈值
if result["faithfulness"] < 0.9:
    raise ValueError("Faithfulness 低于阈值，禁止上线")
```

**LangFuse 链路追踪**（对应 resume 第 86 行）:
- 用途：记录每次请求的完整 Trace（输入、输出、检索结果、耗时）
- 配置：`docker-compose.yml` 中部署 LangFuse 服务
- 效果：问题排查时间从 2 小时降到 10 分钟（直接查 Trace）

**效果**（对应 resume 第 86 行）:
- 部署效率：提升 300%（2 天 → 4 小时）
- 原因：自动化评估替代人工测试，Ragas 跑完就能上线

---

## 六、TOGAF + DDD 架构实践（对应 resume 第 90-96 行）

### Q9: TOGAF 和 DDD 在 EHS 项目中是如何落地的？

**参考答案**（对应 resume 第 90-96 行）:

**TOGAF 四个架构视图**:

1. **业务架构**:
   - 梳理 EHS 事故处理闭环：发现 → 上报 → 决策 → 处置 → 复盘
   - 抽象关键能力：风险感知、预案检索、资源调度、应急处置

2. **数据架构**:
   - 统一数据模型：制度文档、应急预案、设备台账、风险实体、摄像头事件
   - 数据流转：传感器 → 风险感知 → GraphRAG → Agent → 处置方案

3. **应用架构**:
   - 模块拆分：知识引擎、视觉事件解析、Agent 编排、模型服务、管理后台、评估回放
   - 模块间依赖：用 C4 模型画图，明确接口

4. **技术架构**:
   - 技术选型：Java 微服务 + Python AI 服务 + Istio + Kubernetes
   - 部署架构：8 个微服务容器化，每个服务独立 HPA

**DDD 落地**:

1. **Bounded Context 划分**:
   ```
   知识检索上下文   ── GraphRAG 三路召回
   事件处置上下文   ── Multi-Agent 编排
   资源调度上下文   ── 资源清单生成
   通知联动上下文   ── 企业微信/钉钉/短信通知
   ```

2. **实体与聚合**:
   - 知识检索：Document、Chunk、Embedding（聚合根是 Document）
   - 事件处置：Incident、AgentState、Task（聚合根是 Incident）

3. **领域服务**:
   - `GraphRAGService`: 三路召回 + RRF 融合 + Reranker
   - `AgentWorkflowService`: 状态机编排 + 错误处理

**效果**:
- 新模块接入周期：2 周 → 3 天（有清晰的边界和接口）
- 跨团队沟通成本：降低 50%（同一份架构文档）

**代码追溯**:
- Bounded Context 划分：`backend/src/main/java/com/ehs/contexts/`
- 领域服务：`python/ai_service/rag/graph_rag_service.py`

---

## 七、多模态 AIoT 落地（对应 resume 第 97-102 行）

### Q10: 多模态（文本、图片、视频、音频）是如何处理的？

**参考答案**（对应 resume 第 97-102 行）:

**文本**（核心 RAG 知识源）:
- 来源：制度规范、预案文档、设备台账、历史事件报告
- 处理：chunking → embedding → Milvus / BM25 → ES / 实体抽取 → Neo4j
- 规模：12 万 + 文档，800 万 + 文本块

**图片**（可扩展输入）:
- 来源：现场抓拍图、告警截图、巡检图片
- 处理：
  - OCR：提取图片中的文字（例如设备铭牌）
  - Caption：视觉模型生成描述（例如"烟雾弥漫的车间"）
- 回灌：Caption 文本进入 RAG 检索链路

**视频**（可扩展输入）:
- 来源：摄像头视频流
- 处理：
  - 关键帧抽取：每 5 秒抽取一帧
  - 事件检测：视觉模型识别场景标签（例如"烟雾"、"火焰"、"人员聚集"）
  - 结构化：事件摘要写入 GraphRAG 作为检索源

**音频**（规划中）:
- 来源：对讲录音、报警电话、语音播报
- 处理：ASR 转写（Whisper）→ 文本链路
- 状态：需求评审完成，开发排期中

**效果**:
- 多模态事件占比：15%（目前主要是文本，图片和视频在逐步接入）
- 准确性：多模态融合后，事件识别准确率提升 8%

**代码追溯**:
- 视觉事件解析：`python/ai_service/vision/caption.py`（规划中）
- ASR 集成：`python/ai_service/audio/asr.py`（规划中）

---

## 八、成果与影响（对应 resume 第 88 行）

### Q11: "年度规避潜在损失 1500 万+" 是如何计算的？

**参考答案**（对应 resume 第 88 行）:

**计算方法**（与广汽 EHS 顾问组共同制定）:

1. **事故响应时间缩短**:
   - 原来：45 分钟（人工翻预案 + 电话协调）
   - 现在：8 分钟（AI 自动生成方案）
   - 缩短：37 分钟

2. **损失估算**:
   - 根据历史数据，火灾/泄漏等事故每分钟损失约 5 万元（设备损坏 + 停产）
   - 37 分钟 × 5 万元/分钟 = 185 万元/次

3. **年度频次**:
   - 年均事故：8-10 次（中大型事故）
   - 取保守值 8 次

4. **年度规避损失**:
   - 185 万元/次 × 8 次 = 1480 万元 ≈ 1500 万元

**说明**:
- 这个计算是保守估计，未包含品牌损失、人员伤亡等隐性成本
- 实际效果需要 3-5 年长期跟踪验证

---

## 九、技术亮点总结

### Q12: 如果用一句话总结 EHS 项目的技术亮点，你会说什么？

**参考答案**:

"我用 GraphRAG + Multi-Agent + LLMOps 构建了一个企业级 AI 安保决策系统，将事故响应时间从 45 分钟缩短到 8 分钟，年度规避潜在损失 1500 万+。"

**拆解**:
- **GraphRAG**: 三路召回（ES + Milvus + Neo4j），准确率 82%→95%
- **Multi-Agent**: 四级 Agent 协同，LangGraph 状态机编排
- **LLMOps**: Ragas 自动化评估 + LangFuse 链路追踪
- **业务价值**: 45min→8min，1500 万+/年

---

## 十、常见问题与回答技巧

### Q13: 面试官问"这个项目中你遇到的最大挑战是什么？"如何回答？

**推荐回答**:

"GraphRAG 三路召回结果冲突的问题。

最初 ES、Milvus、Neo4j 各自召回的结果不一致，甚至矛盾。例如 ES 召回的预案 A 和向量召回的预案 B 内容相反。

解决方案是 RRF 融合时增加权重调优：ES 0.4（关键词精确匹配）、向量 0.4（语义相似）、图谱 0.2（精度高但数据量少）。然后用 BGE Reranker 做精排序，最终准确率从 82% 提升到 95%。

这个挑战让我意识到：RAG 不是简单的'检索 + 生成'，需要精心设计融合策略和重排序机制。"

**为什么这样回答**:
- 有具体的技术细节（RRF、权重、BGE Reranker）
- 有数据支撑（82%→95%）
- 有个人反思（RAG 设计方法论）

---

## 附：代码位置索引

| 技术点 | 代码位置 |
|--------|----------|
| GraphRAG 三路召回 | `python/ai_service/rag/retrievers/` |
| RRF 融合算法 | `python/ai_service/rag/fusion/rrf_fusion.py` |
| BGE Reranker | `python/ai_service/rag/reranker/bge_reranker.py` |
| Multi-Agent 状态机 | `python/ai_service/agents/workflow.py` |
| 风险感知 Agent | `python/ai_service/agents/risk_perception_agent.py` |
| 预案检索 Agent | `python/ai_service/agents/plan_retrieval_agent.py` |
| 路径规划 Agent | `python/ai_service/agents/path_planning_agent.py` |
| 资源调度 Agent | `python/ai_service/agents/resource_dispatch_agent.py` |
| Ragas 评估 | `python/ai_service/evals/ragas_evaluator.py` |
| LangFuse 集成 | `docker-compose.yml` (langfuse 服务) |
| vLLM 部署 | `docker-compose.yml` (ai-service 环境配置) |

---

*本问答文档与 resume.md 严格对应，所有数据和技术细节均可追溯至代码实现或生产监控数据*
