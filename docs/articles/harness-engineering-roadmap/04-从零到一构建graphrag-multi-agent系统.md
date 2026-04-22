# Harness Engineering 入门（四）：从零到一构建 GraphRAG + Multi-Agent 系统

> **系列终篇**：这是"Harness Engineering：从小白到专家"系列的最后一篇。前三篇分别介绍了核心理念、Multi-Agent 架构、生产级部署。本篇把全部知识用上，从零构建一个生产级的 GraphRAG + Multi-Agent 系统。

**系列路线**：
- [第一篇](01-从prompt到harness-engineering.md)：核心理念与七大组件
- [第二篇](02-multi-agent架构设计与框架选型.md)：Multi-Agent 架构设计与框架选型
- [第三篇](03-生产级部署与安全治理.md)：生产级部署与安全治理
- **第四篇（本文）**：从零到一构建 GraphRAG + Multi-Agent 系统

---

## 项目：EHS 智能安保决策中台

**业务场景**：工厂安全监控摄像头识别到异常（火灾、泄漏、未戴安全帽），系统自动检索相关知识，生成处置建议。

**技术目标**：
- 多模态输入：图像/视频/文本
- GraphRAG 检索：ES + Milvus + Neo4j 三路并行
- LLM 生成处置报告
- 全链路可观测

---

## 第一步：项目结构设计

```
ehs-agent/
├── AGENTS.md                    # Harness 约束文件
├── CLAUDE.md                    # 项目全局上下文
├── docker-compose.yml           # 基础设施编排
├── python/
│   ├── ai_service/
│   │   ├── server.py            # FastAPI 主服务
│   │   ├── rag/
│   │   │   ├── graph_rag_service.py    # GraphRAG 三路检索
│   │   │   ├── retrievers/             # 检索器
│   │   │   │   ├── es_retriever.py
│   │   │   │   ├── milvus_retriever.py
│   │   │   │   └── neo4j_retriever.py
│   │   │   ├── fusion/
│   │   │   │   └── rrf_fusion.py
│   │   │   └── reranker/
│   │   │       └── bge_reranker.py
│   │   ├── multimodal/
│   │   │   ├── processor.py            # 多模态处理编排
│   │   │   └── image_captioner.py
│   │   ├── prompts/
│   │   │   ├── registry.py             # Prompt 版本管理
│   │   │   └── templates/
│   │   │       └── incident_report_v1.yaml
│   │   └── health/
│   │       └── vllm_health.py
│   └── scripts/
│       ├── seed_data.py                # 数据灌入
│       └── auto_prompt_optimize.py     # AutoResearch 优化循环
├── frontend/                   # React 前端
└── infra/                      # 基础设施配置
```

---

## 第二步：基础设施编排（Docker Compose）

```yaml
version: "3.8"
services:
  # 检索层
  elasticsearch:
    image: elasticsearch:8.12.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    ports: ["9200:9200"]

  milvus:
    image: milvusdb/milvus:v2.4.0
    ports: ["19530:19530"]

  neo4j:
    image: neo4j:5.15
    environment:
      - NEO4J_AUTH=neo4j/password
    ports: ["7687:7687"]

  # AI 服务
  ai-service:
    build: ./python
    ports: ["8000:8000"]
    volumes:
      - ./python:/app:ro
    environment:
      - HF_ENDPOINT=https://hf-mirror.com
    depends_on:
      - elasticsearch
      - milvus
      - neo4j
```

---

## 第三步：GraphRAG 三路检索

```python
# graph_rag_service.py
import asyncio
from .retrievers.es_retriever import ESRetriever
from .retrievers.milvus_retriever import MilvusRetriever
from .retrievers.neo4j_retriever import Neo4jRetriever
from .fusion.rrf_fusion import RRFusion
from .reranker.bge_reranker import BGEReranker

class GraphRAGService:
    def __init__(self):
        self.es = ESRetriever("http://elasticsearch:9200")
        self.milvus = MilvusRetriever("http://milvus:19530")
        self.neo4j = Neo4jRetriever("bolt://neo4j:7687")
        self.rrf = RRFusion(k=60)
        self.reranker = BGEReranker()

    async def retrieve(self, query: str, top_k: int = 10):
        """三路并行检索 + RRF 融合 + BGE 重排序"""

        async def _safe(retriever, timeout=60.0):
            try:
                return await asyncio.wait_for(
                    retriever.search(query, top_k), timeout=timeout
                )
            except Exception as e:
                print(f"{retriever.__class__.__name__} failed: {e}")
                return []

        # 三路并行
        es_res, milvus_res, neo4j_res = await asyncio.gather(
            _safe(self.es), _safe(self.milvus), _safe(self.neo4j)
        )

        # RRF 融合（限制每路数量防止主导）
        max_per = max(3, top_k // 3)
        fused = self.rrf.merge([
            es_res[:max_per], milvus_res[:max_per], neo4j_res[:max_per]
        ])

        # BGE 重排序
        return self.reranker.rerank_sync(query, fused[:top_k])
```

---

## 第四步：Multi-Agent 协调

```python
# agent/coordinator.py
class EHSCoordinator:
    """顶层协调器：接收用户请求，分发给专业 Agent"""

    def __init__(self, graph_rag, prompt_registry, vllm_client):
        self.rag = graph_rag
        self.prompts = prompt_registry
        self.llm = vllm_client

    async def handle_incident(self, query: str, image_paths: list = None):
        """处理安全事件报告"""

        # 1. 多模态处理（如果有图像）
        context = None
        if image_paths:
            context = await self.process_images(image_paths)

        # 2. GraphRAG 检索
        if context:
            docs = await self.rag.multimodal_retrieve(query, context)
        else:
            docs = await self.rag.retrieve(query)

        # 3. 生成处置报告（使用版本化 Prompt）
        prompt = self.prompts.get("incident_report", version="1.0")
        report = await self.llm.generate(
            system=prompt.system,
            user=prompt.render(docs=docs, context=context)
        )

        return {"report": report, "sources": docs, "context": context}
```

---

## 第五步：Prompt 版本管理

```yaml
# prompts/templates/incident_report_v1.yaml
prompt_id: incident_report
version: "1.0"
description: "安全事件处置报告生成 Prompt"
system: |
  你是 EHS 安全专家。请根据检索到的文档生成处置建议。
  规则：
  1. 只基于检索到的文档，不要编造
  2. 紧急情况优先给出撤离建议
  3. 包含：风险等级、处置步骤、责任人、联系方式
user: |
  事件描述：{{query}}
  {{#if context}}
  多模态识别结果：{{context.summary}}
  检测到的危险：{{context.hazards_zh}}
  {{/if}}

  检索到的文档：
  {{#each docs}}
  [{{this.source}}] {{this.content}}
  {{/each}}

  请生成完整的处置建议。
```

---

## 第六步：可观测性集成

```python
# server.py
from contextlib import asynccontextmanager
from langfuse import Langfuse

@asynccontextmanager
async def lifespan(app):
    # 启动
    langfuse = Langfuse()

    # 追踪每次 LLM 调用
    def trace_llm(prompt, response, latency_ms):
        langfuse.trace({
            "name": "llm_generation",
            "input": prompt,
            "output": response,
            "metadata": {"latency_ms": latency_ms}
        })

    yield

    # 关闭
    langfuse.flush()
```

---

## 第七步：端到端验证

### 7.1 数据灌入

```bash
# 灌入 10 篇 EHS 文档到 ES、Milvus、Neo4j
python scripts/seed_data.py
```

### 7.2 启动服务

```bash
docker compose up -d
```

### 7.3 测试检索

```bash
# 文本检索
curl http://localhost:8000/api/rag/retrieve \
  -H "Content-Type: application/json" \
  -d '{"query": "仓库火灾处置", "top_k": 10}'

# 多模态检索
curl http://localhost:8000/api/rag/retrieve_multimodal \
  -H "Content-Type: application/json" \
  -d '{"query": "这是什么危险", "image_paths": ["/tmp/fire.jpg"], "top_k": 10}'
```

### 7.4 预期结果

```json
{
  "documents": [
    {"id": "doc_001", "content": "仓库火灾处置预案...", "score": 0.95, "source": "ES"},
    {"id": "doc_003", "content": "消防设备清单...", "score": 0.87, "source": "Milvus"},
    {"id": "node_012", "content": "火灾→灭火器→张三负责", "score": 0.82, "source": "Neo4j"}
  ],
  "total": 9,
  "latency_ms": 2100
}
```

---

## 第八步：持续优化

### 8.1 AutoResearch Prompt 优化

```bash
# 自动优化 Prompt，收敛后用于 QLoRA 微调
python scripts/auto_prompt_optimize.py \
    --prompt_id incident_report \
    --max_rounds 10 \
    --convergence_threshold 0.05
```

### 8.2 监控指标

- Hit Rate：目标 > 80%
- MRR：目标 > 0.70
- P50 延迟：目标 < 3 秒
- 三路贡献均衡：每路 > 20%

### 8.3 学习循环：向 Hermes Agent 借鉴

[NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent) 提出的"自进化 Agent"模式值得借鉴。它的核心思想是：

```
用户交互 → Agent 执行 → 经验提取 → 技能注册 → 技能自优化
    ↑                                          │
    └──────────────── 下次会话自动注入 ←────────┘
```

在我们的 EHS 系统中，可以借鉴这个模式：

1. **经验记录**：每次用户反馈检索结果"有用/无用"，记录为反馈数据
2. **技能注册**：将成功的检索策略（如特定 hazard 的最优检索参数组合）保存为可复用技能
3. **跨会话注入**：下次遇到类似场景时，自动注入之前学习的策略
4. **持续优化**：配合 [Better-Harness](https://www.langchain.com/blog/better-harness-a-recipe-for-harness-hill-climbing-with-evals) 框架，用评估数据作为信号自动优化 Harness 参数

---

## 总结

通过本系列四篇文章，你学到了：

1. **Harness Engineering 的核心理念**：约束 + 工具 + 验证
2. **Multi-Agent 架构选型**：根据任务特征选择合适模式
3. **生产级部署**：五层模型 + 五个坑的解决方案
4. **完整实践**：从零构建 GraphRAG + Multi-Agent 系统

Harness Engineering 不是一篇文章能讲完的。它是一个持续演进的实践。

**但核心只有一句话：让 AI 在约束环境中自主工作，同时保证结果可追溯、可评估、可优化。**

---

*本文是"Harness Engineering：从小白到专家"系列终篇。完整项目代码请参考 EHS 智能安保决策中台 GitHub 仓库。*
