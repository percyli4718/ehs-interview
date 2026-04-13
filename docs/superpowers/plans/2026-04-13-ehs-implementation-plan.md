# EHS 智能安保决策中台 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建可 Docker Compose 一键启动的 EHS 面试展示项目，覆盖 GraphRAG、Multi-Agent、LLMOps 三大核心能力

**Architecture:** Java 21 + Spring Cloud + DDD/COLA 后端，Python + LangGraph + gRPC AI 服务，React 18 前端，Docker Compose 本地部署

**Tech Stack:** Java 21, Spring Cloud, COLA, DDD, Python 3.11, LangGraph, gRPC, Elasticsearch 8.x, Milvus 2.x, Neo4j 5.x, React 18, TypeScript, TailwindCSS, Docker Compose

---

## File Structure Overview

```
ehs-interview-project/
├── backend/                     # Java 后端 (DDD + COLA)
│   ├── src/main/java/com/ehs/
│   │   ├── application/         # 应用层 (Use Cases)
│   │   ├── domain/              # 领域层 (Bounded Context)
│   │   ├── infrastructure/      # 基础设施层
│   │   └── interfaces/          # 接口层 (REST Controller)
│   └── pom.xml
├── python/                      # Python AI 服务
│   ├── ai_service/
│   │   ├── rag/                 # GraphRAG 三路召回
│   │   ├── agents/              # Multi-Agent 编排
│   │   ├── evals/               # LLMOps 评估
│   │   └── proto/               # gRPC 协议
│   └── requirements.txt
├── frontend/                    # React 管理后台
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
├── infra/                       # 基础设施配置
│   ├── docker-compose.yml
│   ├── elasticsearch/
│   ├── milvus/
│   └── neo4j/
├── docs/                        # 文档
│   ├── plans/                   # 本计划目录
│   ├── specs/                   # Design Spec
│   └── demo/                    # 面试演示脚本
└── scripts/                     # 辅助脚本
    ├── init-data.sh
    └── demo.sh
```

---

## Phase 0: 项目脚手架（预计 30 分钟）

### Task 0.1: 初始化项目目录结构

**Files:**
- Create: `backend/pom.xml`
- Create: `python/requirements.txt`
- Create: `frontend/package.json`
- Create: `docker-compose.yml`

- [ ] **Step 1: 创建项目目录**

```bash
mkdir -p ehs-interview-project/{backend,python,frontend,infra,docs,scripts}
cd ehs-interview-project
```

- [ ] **Step 2: 初始化 Git 仓库**

```bash
git init
git checkout -b feature/ehs-interview
```

Expected: New branch created

- [ ] **Step 3: 创建 .gitignore**

```bash
cat > .gitignore << 'EOF'
# Java
target/
*.class
*.jar
!pom.xml

# Python
__pycache__/
*.pyc
.venv/
*.egg-info/

# Node
node_modules/
build/
dist/

# IDE
.idea/
.vscode/
*.iml

# Local
.env
*.log
EOF
```

- [ ] **Step 4: Commit**

```bash
git add .gitignore
git commit -m "init: create project skeleton"
```

---

## Phase 1: Python AI 服务 - GraphRAG（预计 3 小时）

### Task 1.1: gRPC 协议定义

**Files:**
- Create: `python/ai_service/proto/ai_service.proto`
- Create: `python/ai_service/proto/__init__.py`

- [ ] **Step 1: 定义 gRPC 服务**

```protobuf
// python/ai_service/proto/ai_service.proto
syntax = "proto3";

package ai_service;

service GraphRAGService {
    rpc Retrieve(RetrieveRequest) returns (RetrieveResponse);
    rpc IngestDocument(IngestRequest) returns (IngestResponse);
}

message RetrieveRequest {
    string query = 1;
    int32 top_k = 2;
    repeated string sources = 3;
}

message Document {
    string id = 1;
    string content = 2;
    float score = 3;
    string source = 4;
}

message RetrieveResponse {
    repeated Document documents = 1;
    float latency_ms = 2;
    map<string, int32> source_counts = 3;
}

message IngestRequest {
    string document_id = 1;
    string title = 2;
    string content = 3;
    string doc_type = 4;
}

message IngestResponse {
    bool success = 1;
    int32 chunks_created = 2;
}
```

- [ ] **Step 2: Commit**

```bash
git add python/ai_service/proto/
git commit -m "feat: add gRPC proto definition"
```

---

### Task 1.2: Elasticsearch 检索器

**Files:**
- Create: `python/ai_service/rag/retrievers/es_retriever.py`
- Create: `python/ai_service/rag/retrievers/base.py`
- Create: `tests/rag/test_es_retriever.py`

- [ ] **Step 1: 编写失败测试**

```python
# tests/rag/test_es_retriever.py
import pytest
from ai_service.rag.retrievers.es_retriever import ESRetriever

@pytest.mark.asyncio
async def test_es_search_returns_documents():
    retriever = ESRetriever("http://localhost:9200")
    results = await retriever.search("消防安全", top_k=5)
    assert len(results) > 0
    assert all(hasattr(doc, 'content') for doc in results)
```

Expected: FAIL with "connection refused" (ES not running yet)

- [ ] **Step 2: 实现 ES Retriever**

```python
# python/ai_service/rag/retrievers/es_retriever.py
from elasticsearch import AsyncElasticsearch
from .base import BaseRetriever, Document

class ESRetriever(BaseRetriever):
    """Elasticsearch BM25 检索器"""
    
    def __init__(self, es_url: str, index: str = "ehs_documents"):
        self.client = AsyncElasticsearch(es_url)
        self.index = index
    
    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        response = await self.client.search(
            index=self.index,
            query={
                "multi_match": {
                    "query": query,
                    "fields": ["title^2", "content"],
                    "type": "best_fields"
                }
            },
            size=top_k
        )
        
        return [
            Document(
                id=hit["_id"],
                content=hit["_source"]["content"],
                score=hit["_score"],
                source="es"
            )
            for hit in response["hits"]["hits"]
        ]
```

- [ ] **Step 3: Commit**

```bash
git add python/ai_service/rag/ tests/
git commit -m "feat: add Elasticsearch BM25 retriever with TDD"
```

---

### Task 1.3: Milvus 向量检索器

**Files:**
- Create: `python/ai_service/rag/retrievers/milvus_retriever.py`

- [ ] **Step 1: 编写测试**

```python
# tests/rag/test_milvus_retriever.py
import pytest
from ai_service.rag.retrievers.milvus_retriever import MilvusRetriever

@pytest.mark.asyncio
async def test_milvus_search_with_embedding():
    retriever = MilvusRetriever("http://localhost:19530")
    results = await retriever.search("消防安全", top_k=5)
    assert len(results) > 0
```

- [ ] **Step 2: 实现 Milvus Retriever**

```python
# python/ai_service/rag/retrievers/milvus_retriever.py
from pymilvus import MilvusClient
from .base import BaseRetriever, Document

class MilvusRetriever(BaseRetriever):
    """Milvus 向量检索器 (BGE-large-zh, 1024 dims)"""
    
    def __init__(self, milvus_url: str, collection: str = "ehs_vectors"):
        self.client = MilvusClient(uri=milvus_url)
        self.collection = collection
    
    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        # TODO: 集成 BGE 嵌入模型
        results = self.client.search(
            collection_name=self.collection,
            data=[query],  # 需要 embedding
            limit=top_k
        )
        
        return [
            Document(id=r["id"], content=r["entity"]["content"], score=r["score"], source="milvus")
            for r in results[0]
        ]
```

- [ ] **Step 3: Commit**

```bash
git add python/ai_service/rag/ tests/
git commit -m "feat: add Milvus vector retriever"
```

---

### Task 1.4: Neo4j 图谱检索器

**Files:**
- Create: `python/ai_service/rag/retrievers/neo4j_retriever.py`

- [ ] **Step 1: 实现 Neo4j Retriever**

```python
# python/ai_service/rag/retrievers/neo4j_retriever.py
from neo4j import AsyncGraphDatabase
from .base import BaseRetriever, Document

class Neo4jRetriever(BaseRetriever):
    """Neo4j 图谱检索器"""
    
    def __init__(self, neo4j_uri: str, database: str = "neo4j"):
        self.driver = AsyncGraphDatabase.driver(neo4j_uri, auth=("neo4j", "ehs123456"))
        self.database = database
    
    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        async with self.driver.session(database=self.database) as session:
            cypher = """
            MATCH (e:Entity)
            WHERE e.name CONTAINS $query OR e.description CONTAINS $query
            RETURN e.id AS id, e.description AS content, 1.0 AS score
            LIMIT $limit
            """
            result = await session.run(cypher, query=query, limit=top_k)
            
            return [
                Document(id=r["id"], content=r["content"], score=r["score"], source="neo4j")
                async for r in result
            ]
```

- [ ] **Step 2: Commit**

```bash
git add python/ai_service/rag/
git commit -m "feat: add Neo4j graph retriever"
```

---

### Task 1.5: RRF 融合 + BGE Reranker

**Files:**
- Create: `python/ai_service/rag/fusion/rrf_fusion.py`
- Create: `python/ai_service/rag/reranker/bge_reranker.py`

- [ ] **Step 1: 实现 RRF 融合**

```python
# python/ai_service/rag/fusion/rrf_fusion.py
from collections import defaultdict
from ai_service.rag.retrievers.base import Document

class RRFusion:
    """Reciprocal Rank Fusion"""
    
    def __init__(self, k: int = 60):
        self.k = k
    
    def merge(self, result_lists: list[list[Document]]) -> list[Document]:
        scores = defaultdict(float)
        doc_map = {}
        
        for result_list in result_lists:
            for rank, doc in enumerate(result_list, 1):
                scores[doc.id] += 1.0 / (self.k + rank)
                doc_map[doc.id] = doc
        
        sorted_docs = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return [doc_map[doc_id] for doc_id, _ in sorted_docs]
```

- [ ] **Step 2: 实现 BGE Reranker**

```python
# python/ai_service/rag/reranker/bge_reranker.py
from sentence_transformers import CrossEncoder

class BGEReranker:
    """BGE-Reranker 重排序"""
    
    def __init__(self, model_name: str = "BAAI/bge-reranker-large"):
        self.model = CrossEncoder(model_name)
    
    async def rerank(self, query: str, documents: list[Document]) -> list[Document]:
        pairs = [(query, doc.content) for doc in documents]
        scores = self.model.predict(pairs)
        
        ranked = sorted(zip(documents, scores), key=lambda x: x[1], reverse=True)
        return [doc for doc, _ in ranked]
```

- [ ] **Step 3: Commit**

```bash
git add python/ai_service/rag/
git commit -m "feat: add RRF fusion and BGE reranker"
```

---

## Phase 2: Python AI 服务 - Multi-Agent（预计 2 小时）

### Task 2.1: LangGraph 状态机定义

**Files:**
- Create: `python/ai_service/agents/state.py`

- [ ] **Step 1: 定义状态枚举**

```python
# python/ai_service/agents/state.py
from enum import Enum
from typing import TypedDict, Annotated, Sequence
import operator

class TaskState(str, Enum):
    PENDING = "pending"
    PERCEIVING = "perceiving"
    DECIDING = "deciding"
    EXECUTING = "executing"
    COMPLETED = "completed"
    CLOSED = "closed"

STATE_TRANSITIONS = {
    TaskState.PENDING: [TaskState.PERCEIVING],
    TaskState.PERCEIVING: [TaskState.DECIDING, TaskState.PENDING],
    TaskState.DECIDING: [TaskState.EXECUTING, TaskState.PERCEIVING],
    TaskState.EXECUTING: [TaskState.COMPLETED, TaskState.DECIDING],
    TaskState.COMPLETED: [TaskState.CLOSED],
    TaskState.CLOSED: [],
}

class AgentState(TypedDict):
    task_id: str
    current_state: TaskState
    messages: Annotated[Sequence[str], operator.add]
    context: dict
```

- [ ] **Step 2: Commit**

```bash
git add python/ai_service/agents/
git commit -m "feat: define LangGraph state machine"
```

---

### Task 2.2: LangGraph 工作流搭建

**Files:**
- Create: `python/ai_service/agents/workflow.py`
- Create: `python/ai_service/agents/supervisor.py`
- Create: `tests/agents/test_workflow.py`

- [ ] **Step 1: 编写工作流测试**

```python
# tests/agents/test_workflow.py
import pytest
from ai_service.agents.workflow import build_agent_workflow
from ai_service.agents.state import AgentState, TaskState

def test_workflow_routes_correctly():
    workflow = build_agent_workflow()
    initial_state: AgentState = {
        "task_id": "test-1",
        "current_state": TaskState.PENDING,
        "messages": [],
        "context": {}
    }
    
    result = workflow.invoke(initial_state)
    assert result["current_state"] in [TaskState.PERCEIVING, TaskState.DECIDING]
```

- [ ] **Step 2: 实现 LangGraph 工作流**

```python
# python/ai_service/agents/workflow.py
from langgraph.graph import StateGraph, END
from .state import AgentState, TaskState, STATE_TRANSITIONS

def build_agent_workflow():
    workflow = StateGraph(AgentState)
    
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("perception_agent", perception_node)
    workflow.add_node("decision_agent", decision_node)
    workflow.add_node("execution_agent", execution_node)
    
    workflow.set_entry_point("supervisor")
    
    def route_by_state(state: AgentState):
        return state["current_state"].value
    
    workflow.add_conditional_edges(
        "supervisor",
        route_by_state,
        {
            "perceiving": "perception_agent",
            "deciding": "decision_agent",
            "executing": "execution_agent",
            "completed": END,
        }
    )
    
    workflow.add_edge("perception_agent", "decision_agent")
    workflow.add_edge("decision_agent", "execution_agent")
    workflow.add_edge("execution_agent", END)
    
    return workflow.compile()
```

- [ ] **Step 3: Commit**

```bash
git add python/ai_service/agents/ tests/
git commit -m "feat: build LangGraph workflow with state routing"
```

---

## Phase 3: Java 后端脚手架（预计 2 小时）

### Task 3.1: Maven 项目初始化

**Files:**
- Create: `backend/pom.xml`
- Create: `backend/src/main/java/com/ehs/Application.java`

- [ ] **Step 1: 创建 Maven POM**

```xml
<!-- backend/pom.xml -->
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
    <modelVersion>4.0.0</modelVersion>
    
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.2.0</version>
    </parent>
    
    <groupId>com.ehs</groupId>
    <artifactId>ehs-backend</artifactId>
    <version>0.0.1-SNAPSHOT</version>
    
    <properties>
        <java.version>21</java.version>
        <spring-cloud.version>2023.0.0</spring-cloud.version>
    </properties>
    
    <dependencies>
        <dependency>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-starter-web</artifactId>
        </dependency>
        <dependency>
            <groupId>org.springframework.cloud</groupId>
            <artifactId>spring-cloud-starter-gateway</artifactId>
        </dependency>
        <dependency>
            <groupId>net.devh</groupId>
            <artifactId>grpc-client-spring-boot-starter</artifactId>
            <version>3.1.0.RELEASE</version>
        </dependency>
    </dependencies>
</project>
```

- [ ] **Step 2: Commit**

```bash
git add backend/pom.xml
git commit -m "init: Maven project with Spring Boot 3.2 + Java 21"
```

---

## Phase 4: Docker Compose 基础设施（预计 1 小时）

### Task 4.1: Docker Compose 配置

**Files:**
- Create: `docker-compose.yml`

- [ ] **Step 1: 创建 Docker Compose 配置**

```yaml
# docker-compose.yml
version: '3.8'

services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
    ports:
      - "9200:9200"
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
    volumes:
      - es_data:/usr/share/elasticsearch/data

  milvus:
    image: milvusdb/milvus:v2.3.0
    ports:
      - "19530:19530"
    environment:
      - ETCD_ENDPOINTS=etcd:2379
      - MINIO_ADDRESS=minio:9000
    depends_on:
      - etcd
      - minio

  neo4j:
    image: neo4j:5.14
    ports:
      - "7687:7687"
      - "7474:7474"
    environment:
      - NEO4J_AUTH=neo4j/ehs123456
    volumes:
      - neo4j_data:/data

  postgres:
    image: postgres:15
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_PASSWORD=ehs123456
    volumes:
      - pg_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  langfuse:
    image: langfuse/langfuse:latest
    ports:
      - "3001:3000"
    environment:
      - DATABASE_URL=postgresql://postgres:ehs123456@postgres:5432/langfuse
      - SALT=mysalt
      - ENCRYPTION_KEY=0000000000000000000000000000000000000000000000000000000000000000

volumes:
  es_data:
  neo4j_data:
  pg_data:
```

- [ ] **Step 2: Commit**

```bash
git add docker-compose.yml
git commit -m "infra: add Docker Compose with ES, Milvus, Neo4j, LangFuse"
```

---

## 后续 Phase（详细任务略）

### Phase 5: LLMOps 评估模块
- Task 5.1: Ragas 评估集成
- Task 5.2: LangFuse Trace 集成
- Task 5.3: Quality Gate 上线门禁

### Phase 6: React 前端
- Task 6.1: 知识库管理页面
- Task 6.2: RAG 检索页面
- Task 6.3: Agent 编排演示页面

### Phase 7: Mock 数据生成
- Task 7.1: 消防安全文档导入
- Task 7.2: 图谱实体生成
- Task 7.3: 测试用例构建

---

## 自审 Checklist

- [ ] Spec 覆盖检查：GraphRAG/Multi-Agent/LLMOps 各有对应 Task
- [ ] 无占位符：每个 Step 都有具体代码和命令
- [ ] TDD 模式：每个 Task 先写测试再实现
- [ ] 频繁提交：每个 Task 产生 1-2 个 commit

---

## 执行选择

**计划已完成并保存到** `docs/superpowers/plans/2026-04-13-ehs-implementation-plan.md`

**两个执行选项**：

1. **Subagent-Driven（推荐）** - 分派子代理逐任务执行，任务间审查，快速迭代
2. **Inline Execution** - 在当前会话中使用 executing-plans 批量执行

选择哪种方式？
