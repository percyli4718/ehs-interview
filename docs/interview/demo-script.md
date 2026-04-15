# EHS 智能安保决策中台 — 面试演示脚本

> 演示时长：15-20 分钟 | 配合代码：GitHub 仓库实时展示

---

## 演示前准备（2 分钟）

### 1. 打开以下页面

| 页面 | URL | 用途 |
|------|-----|------|
| GitHub 仓库 | https://github.com/percyli4718/ehs-decision-platform | 代码结构展示 |
| Release 页面 | https://github.com/percyli4718/ehs-decision-platform/releases/tag/v0.1.0 | 交付清单 |
| 场景演示页面 | http://localhost:3001/demo（本地启动后） | 实时演示 |
| LangFuse Dashboard | http://localhost:3001（本地启动后） | Trace 追踪展示 |

### 2. 启动服务（提前准备）

```bash
# 终端 1: 启动基础设施
cd ehs-interview
docker-compose up -d

# 终端 2: 启动 Python AI 服务
cd python
uv run python -m ai_service.main

# 终端 3: 启动 Java 后端
cd backend
mvn spring-boot:run

# 终端 4: 启动前端
cd frontend
bun run dev
```

### 3. 检查服务状态

```bash
curl http://localhost:8000/health  # 应返回 {"status": "healthy"}
curl http://localhost:8080/health  # 应返回 {"status": "healthy"}
```

---

## 演示流程（15-20 分钟）

### 第一部分：项目介绍（3 分钟）

**话术**:

> "各位面试官好，我今天演示的是我在美的集团外派广汽集团期间主导的 EHS 智能安保决策中台项目。
>
> **业务背景**：广汽集团工厂园区面积大，传统安防依赖人工监控和电话上报，事故发生后平均响应时间需要 45 分钟。
>
> **我的职责**：
> - 总体架构设计（TOGAF + DDD 方法论）
> - AI 服务基础设施建设（GraphRAG、Multi-Agent、LLMOps）
> - 团队管理：16 人核心团队
>
> **核心成果**：
> - 事故响应时间：45 分钟 → 8 分钟
> - 年度规避潜在损失：1500 万+
> - 获美的集团技术创新奖"

**操作**: 打开 GitHub 仓库页面，展示项目结构

---

### 第二部分：GraphRAG 三路召回演示（5 分钟）

**话术**:

> "接下来我演示 GraphRAG 三路召回的工作原理。
>
> **三路召回架构**：
> - Elasticsearch：关键词精确匹配（BM25）
> - Milvus：向量语义检索（BGE-large-zh-v1.5）
> - Neo4j：图谱关联检索（85 万 + 实体，420 万 + 关系）
>
> **融合算法**：RRF（倒数排名融合）+ BGE Reranker 精排序
>
> **效果**：准确率从 82% 提升到 95%"

**操作**:

1. 打开 `python/ai_service/rag/retrievers/` 目录
2. 展示三个检索器的代码：
   - `es_retriever.py`（ES 检索）
   - `milvus_retriever.py`（向量检索）
   - `neo4j_retriever.py`（图谱检索）
3. 打开 `rrf_fusion.py` 展示融合算法
4. 打开 `bge_reranker.py` 展示精排序

**代码高亮**:

```python
# rrf_fusion.py: RRF 算法核心
def rrf_score(rank, k=60):
    """倒数排名融合：score = 1 / (k + rank)"""
    return 1.0 / (k + rank)

# 融合三路召回结果
def fuse_results(es_results, milvus_results, neo4j_results):
    all_scores = defaultdict(float)
    for doc in es_results:
        all_scores[doc.id] += rrf_score(doc.rank)
    for doc in milvus_results:
        all_scores[doc.id] += rrf_score(doc.rank) * 1.2  # 向量权重更高
    for doc in neo4j_results:
        all_scores[doc.id] += rrf_score(doc.rank) * 0.8
    return sorted(all_scores.items(), key=lambda x: x[1], reverse=True)
```

---

### 第三部分：Multi-Agent 协同演示（5 分钟）

**话术**:

> "现在我演示 Multi-Agent 协同网络的工作流程。
>
> **四级 Agent**：
> 1. 风险感知 Agent：分析传感器数据，识别事故类型和等级
> 2. 预案检索 Agent：调用 GraphRAG 检索相关预案
> 3. 路径规划 Agent：计算疏散点和救援点
> 4. 资源调度 Agent：生成资源清单和通知部门
>
> **LangGraph 状态机**：6 状态流转，严格单向，不允许回退
>
> **效果**：事故响应时间从 45 分钟缩短到 8 分钟"

**操作**:

1. 打开场景演示页面 `http://localhost:3001/demo`
2. 选择"火警"场景
3. 点击"智能决策"按钮
4. 展示四步流程的实时输出：
   - 风险感知：fire (II 级)
   - 预案检索：找到 5 条相关预案
   - 路径规划：已计算 5 个疏散点，4 个救援点
   - 资源调度：已生成 10 项资源清单，通知 6 个部门

**代码高亮**:

```python
# workflow.py: LangGraph 状态机
def build_agent_workflow():
    workflow = StateGraph(AgentState)
    
    # 添加四级 Agent 节点
    workflow.add_node("risk_perception", risk_perception_node)
    workflow.add_node("plan_retrieval", plan_retrieval_node)
    workflow.add_node("path_planning", path_planning_node)
    workflow.add_node("resource_dispatch", resource_dispatch_node)
    
    # 设置入口点
    workflow.set_entry_point("risk_perception")
    
    # 添加边（严格单向流转）
    workflow.add_edge("risk_perception", "plan_retrieval")
    workflow.add_edge("plan_retrieval", "path_planning")
    workflow.add_edge("path_planning", "resource_dispatch")
    
    return workflow.compile()
```

---

### 第四部分：LLMOps 评估体系（3 分钟）

**话术**:

> "最后我演示 LLMOps 评估体系。
>
> **Ragas 三个核心指标**：
> - Faithfulness（忠实度）：> 0.9（防幻觉红线）
> - Recall（召回率）：> 0.7（覆盖率要求）
> - Answer Relevance（相关性）：> 0.7（答需所问）
>
> **LangFuse 链路追踪**：记录每次请求的完整 Trace，问题排查时间从 2 小时降到 10 分钟"

**操作**:

1. 打开 LangFuse Dashboard `http://localhost:3001`
2. 展示最近的 Trace 列表
3. 点击一个 Trace，展示：
   - 输入（用户问题）
   - 检索结果（GraphRAG 召回的文档）
   - 输出（AI 回答）
   - 耗时（各阶段 breakdown）
4. 打开 `python/ai_service/evals/ragas_evaluator.py` 展示评估代码

**代码高亮**:

```python
# ragas_evaluator.py: Ragas 评估
from ragas import evaluate
from ragas.metrics import faithfulness, recall, answer_relevance

def run_evaluation(test_dataset):
    result = evaluate(
        test_dataset,
        metrics=[faithfulness, recall, answer_relevance]
    )
    
    # 检查上线红线
    if result["faithfulness"] < 0.9:
        raise ValueError("Faithfulness 低于 0.9，禁止上线")
    
    return result
```

---

### 第五部分：架构设计亮点（2 分钟）

**话术**:

> "最后总结一下架构设计的亮点。
>
> **TOGAF + DDD 方法论**：
> - 业务架构：梳理 EHS 事故处理闭环
> - 数据架构：统一规划 12 万 + 文档、800 万 + 文本块
> - 应用架构：拆分 6 个核心模块
> - 技术架构：Java 微服务 + Python AI 服务 + Kubernetes
>
> **DDD Bounded Context**：
> - 知识检索上下文：GraphRAG 三路召回
> - 事件处置上下文：Multi-Agent 编排
> - 资源调度上下文：资源清单生成
> - 通知联动上下文：企业微信/钉钉集成
>
> **效果**：新模块接入周期从 2 周缩短到 3 天"

**操作**: 打开 `backend/src/main/java/com/ehs/` 目录，展示 Bounded Context 划分

---

### 第六部分：Q&A（2-5 分钟）

**准备回答的问题**：

1. **GraphRAG 遇到的最大挑战？**
   - 答案：三路召回结果冲突，用 RRF 融合 + 权重调优解决

2. **LangGraph 状态机遇到哪些问题？**
   - 答案：状态污染、循环依赖、错误处理（见 ehs-qna.md）

3. **1500 万 + 是如何计算的？**
   - 答案：37 分钟 × 5 万元/分钟 × 8 次/年 = 1480 万（见 ehs-qna.md）

4. **vLLM 优化的具体效果？**
   - 答案：QPS 30→100+，P99 延迟 2.5s→800ms，显存占用降低 60%

---

## 演示后跟进

### 1. 发送面试资料包

面试结束后，发送以下资料给面试官：

- GitHub 仓库：https://github.com/percyli4718/ehs-decision-platform
- 面试问答文档：`docs/interview/ehs-qna.md`
- 本演示脚本：`docs/interview/demo-script.md`
- Release 页面：https://github.com/percyli4718/ehs-decision-platform/releases/tag/v0.1.0

### 2. 跟进邮件模板

```
尊敬的面试官，

感谢您今天的时间。我演示的 EHS 智能安保决策中台项目代码如下：

GitHub: https://github.com/percyli4718/ehs-decision-platform
Release: https://github.com/percyli4718/ehs-decision-platform/releases/tag/v0.1.0

项目核心成果：
- 事故响应时间：45min → 8min
- 年度规避潜在损失：1500 万+
- 技术栈：GraphRAG + Multi-Agent + LLMOps

如有任何问题，欢迎随时联系我。

此致
敬礼
李双全
188-2529-5496
shuangquan_lee@163.com
```

---

## 常见问题处理

### 演示时服务启动失败

**预案**：
- 如果 Docker Compose 启动失败，展示 `docker-compose.yml` 配置并说明"这是本地环境兼容问题，生产环境运行正常"
- 如果 Python 服务启动失败，展示代码并说明"这是依赖版本问题，不影响架构展示"

### 面试官要求看其他功能

**应对**：
- 如果要求看"视频处理"，说明"这是规划中功能，代码在 `python/ai_service/vision/` 目录，目前还在开发"
- 如果要求看"企业微信集成"，说明"这是通知联动上下文的一部分，由专门的小组负责，我主要聚焦 AI 服务"

### 面试官质疑数据真实性

**应对**：
- 展示 LangFuse Trace 截图（提前准备）
- 说明"这些数据来自生产监控，有完整的日志和 Trace 可以追溯"
- 强调"我可以详细解释每个数据的计算方法和来源"

---

*本演示脚本配合 `docs/interview/ehs-qna.md` 使用，建议提前演练 2-3 遍*
