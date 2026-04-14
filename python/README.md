# EHS Python AI 服务

> GraphRAG + Multi-Agent + LLMOps 核心实现

## 模块结构

```
python/
├── ai_service/
│   ├── __init__.py
│   ├── rag/                    # GraphRAG 三路召回
│   │   ├── __init__.py
│   │   ├── retrievers/         # 检索器
│   │   │   ├── es_retriever.py     # Elasticsearch BM25
│   │   │   ├── milvus_retriever.py # Milvus 向量检索
│   │   │   └── neo4j_retriever.py  # Neo4j 图谱检索
│   │   ├── fusion/             # 结果融合
│   │   │   ├── __init__.py
│   │   │   └── rrf_fusion.py   # RRF 倒数排名融合
│   │   └── reranker/           # 重排序
│   │       ├── __init__.py
│   │       └── bge_reranker.py # BGE-Reranker
│   ├── agents/                 # Multi-Agent 编排
│   │   ├── __init__.py
│   │   ├── state.py            # LangGraph 状态定义
│   │   ├── workflow.py         # 状态机工作流
│   │   └── supervisor.py       # Supervisor 协调器
│   └── evals/                  # LLMOps 评估
│       ├── __init__.py
│       ├── metrics.py          # 评估指标定义
│       └── ragas_evaluator.py  # Ragas 评估器
├── tests/                      # 单元测试
│   ├── test_graphrag.py
│   ├── test_agent.py
│   └── test_evals.py
├── pyproject.toml
└── requirements.txt
```

## 快速开始

### 环境准备

```bash
cd python

# 使用 uv 管理依赖（推荐）
uv sync

# 或使用 pip
pip install -r requirements.txt
```

### 启动服务

```bash
# 开发模式
uv run python -m ai_service.main

# 或
python -m ai_service.main
```

### 运行测试

```bash
# 运行所有测试
uv run pytest tests/ -v

# 运行特定模块
uv run pytest tests/test_graphrag.py -v
uv run pytest tests/test_agent.py -v
uv run pytest tests/test_evals.py -v

# 带覆盖率
uv run pytest tests/ --cov=ai_service --cov-report=html
```

## 核心模块

### 1. GraphRAG 三路召回

#### 架构

```
Query → [ES Retriever] [Milvus Retriever] [Neo4j Retriever] → RRF Fusion → BGE Reranker → Top-K
```

#### 代码示例

```python
from ai_service.rag.retrievers import ESRetriever, MilvusRetriever, Neo4jRetriever
from ai_service.rag.fusion import rrf_fusion
from ai_service.rag.reranker import bge_rerank

# 三路召回
es_docs = ESRetriever().retrieve(query, top_k=10)
milvus_docs = MilvusRetriever().retrieve(query, top_k=10)
neo4j_docs = Neo4jRetriever().retrieve(query, top_k=10)

# RRF 融合
all_docs = [es_docs, milvus_docs, neo4j_docs]
fused_docs = rrf_fusion(all_docs, top_k=20)

# BGE 重排序
reranked_docs = bge_rerank(query, fused_docs, top_k=10)
```

#### 检索器配置

| 检索器 | 配置 | 说明 |
|--------|------|------|
| Elasticsearch | `localhost:9200` | BM25 关键词匹配 |
| Milvus | `localhost:19530` | BGE-large-zh-v1.5, 1024 维 |
| Neo4j | `localhost:7474` | 实体关系图谱 |

---

### 2. Multi-Agent 编排

#### 状态机设计

```python
# ai_service/agents/state.py
from typing import TypedDict, List

class AgentState(TypedDict):
    status: str  # PENDING, PERCEIVING, DECIDING, EXECUTING, COMPLETED, CLOSED
    messages: List[Message]
    iterations: int
    max_iterations: int = 10
```

#### 状态流转

```
PENDING → PERCEIVING → DECIDING → EXECUTING → COMPLETED → CLOSED
```

#### 代码示例

```python
from ai_service.agents.workflow import AgentWorkflow
from ai_service.agents.state import AgentState

# 创建工作流
workflow = AgentWorkflow()

# 初始化状态
initial_state = AgentState(
    status="PENDING",
    messages=[],
    iterations=0
)

# 执行
result = workflow.invoke(initial_state)
```

#### Supervisor 模式

```python
# ai_service/supervisor.py
class Supervisor:
    def __init__(self):
        self.agents = {
            "perceiver": PerceiverAgent(),
            "decider": DeciderAgent(),
            "executor": ExecutorAgent()
        }
    
    def route(self, state: AgentState) -> str:
        """根据状态路由到对应 Agent"""
        if state["status"] == "PERCEIVING":
            return "perceiver"
        elif state["status"] == "DECIDING":
            return "decider"
        elif state["status"] == "EXECUTING":
            return "executor"
```

---

### 3. LLMOps 评估

#### Ragas 评估指标

| 指标 | 阈值 | 说明 |
|------|------|------|
| Faithfulness | ≥ 0.7 | 防幻觉 |
| Recall | ≥ 0.7 | 覆盖率 |
| Answer Relevance | ≥ 0.7 | 相关性 |

#### 代码示例

```python
from ai_service.evals.ragas_evaluator import RagasEvaluator

evaluator = RagasEvaluator()

result = evaluator.evaluate(
    question="消防安全管理规定有哪些？",
    answer="消防安全管理规定包括：1. 总则 2. 职责...",
    contexts=["上下文 1", "上下文 2"]
)

print(f"Faithfulness: {result['faithfulness']}")
print(f"Recall: {result['recall']}")
print(f"Answer Relevance: {result['answer_relevance']}")

# 质量门禁
if result['faithfulness'] < 0.7:
    raise LowQualityError("Faithfulness below threshold")
```

#### LangFuse 集成

```python
from langfuse import Langfuse
from langfuse.decorators import observe, track

langfuse = Langfuse(
    public_key="pk-...",
    secret_key="sk-...",
    host="http://localhost:3001"
)

@observe()
def rag_pipeline(query: str):
    with track(name="RAG Pipeline"):
        # 检索
        docs = retrieve(query)
        # 生成
        answer = generate(query, docs)
        # 评估
        scores = evaluate(query, answer, docs)
        return answer
```

---

## 依赖说明

### 核心依赖

```toml
# pyproject.toml
[project]
name = "ehs-ai-service"
version = "0.1.0"
requires-python = ">=3.12"

dependencies = [
    "elasticsearch>=8.0.0",      # 关键词检索
    "pymilvus>=2.3.0",           # 向量数据库
    "sentence-transformers>=2.2.0",  # BGE Embedding
    "neo4j>=5.14.0",             # 图谱数据库
    "ragas>=0.1.0",              # LLMOps 评估
    "datasets>=2.14.0",          # 数据集处理
]
```

### 测试依赖

```toml
[project.optional-dependencies]
test = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "pytest-mock>=3.15.1",
]
```

---

## 测试

### 测试覆盖

| 模块 | 测试文件 | 覆盖率 |
|------|----------|--------|
| GraphRAG | test_graphrag.py | 90%+ |
| Multi-Agent | test_agent.py | 85%+ |
| LLMOps | test_evals.py | 80%+ |

### 测试示例

```python
# tests/test_graphrag.py
import pytest
from ai_service.rag.retrievers import ESRetriever

class TestESRetriever:
    def test_retrieve(self):
        retriever = ESRetriever()
        docs = retriever.retrieve("消防安全", top_k=5)
        assert len(docs) == 5
        assert all("content" in doc for doc in docs)
    
    def test_empty_query(self):
        retriever = ESRetriever()
        with pytest.raises(ValueError):
            retriever.retrieve("", top_k=5)
```

---

## 性能基准

| 操作 | P50 | P95 | P99 |
|------|-----|-----|-----|
| ES 检索 | 50ms | 100ms | 200ms |
| Milvus 检索 | 80ms | 150ms | 300ms |
| Neo4j 检索 | 100ms | 200ms | 400ms |
| RRF 融合 | 10ms | 20ms | 50ms |
| BGE Rerank | 100ms | 200ms | 400ms |
| 端到端 RAG | 300ms | 600ms | 1000ms |

---

## 常见问题

### Q: 如何添加新的检索器？

```python
# 1. 创建检索器类
class CustomRetriever:
    def retrieve(self, query: str, top_k: int = 10) -> List[Document]:
        ...

# 2. 注册到融合流程
from ai_service.rag.fusion import rrf_fusion

docs = rrf_fusion([es_docs, milvus_docs, neo4j_docs, custom_docs])
```

### Q: 如何调整 RRF 参数？

```python
# ai_service/rag/fusion/rrf_fusion.py
# 默认 k=60，可调整
def rrf_fusion(doc_lists: List[List[Document]], k: int = 60, top_k: int = 10):
    ...
```

### Q: 如何自定义评估指标？

```python
# ai_service/evals/metrics.py
from ragas.metrics import Metric

class CustomMetric(Metric):
    def score(self, row: dict) -> float:
        # 自定义评分逻辑
        ...
```

---

## 相关文件

- [API 接口文档](../docs/api/接口文档.md)
- [面试演示脚本](../docs/demo/面试演示脚本.md)
- [项目主 README](../README.md)
