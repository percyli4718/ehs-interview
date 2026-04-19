# EHS 智能安保决策中台（面试展示项目）

> 基于 GraphRAG + Multi-Agent + LLMOps 的企业级 AI 安保决策系统

> **⚠️ 演示环境声明**：本项目为面试展示项目，所有密码（`ehs123456`、`minioadmin` 等）均为弱密码且明文存储在代码和 K8s manifests 中，未使用 Secret 管理或加密方案。生产环境必须使用 Sealed Secrets / SOPS / External Secrets Operator，禁止将任何凭据提交到版本控制。

## 核心能力

- **GraphRAG 三路召回**: Elasticsearch (BM25) + Milvus (向量) + Neo4j (图谱) + BGE Reranker
- **Multi-Agent 编排**: LangGraph 状态机，6 状态流转 (PENDING → PERCEIVING → DECIDING → EXECUTING → COMPLETED → CLOSED)
- **LLMOps 评估**: Ragas (Faithfulness/Recall/Answer Relevance) + LangFuse Trace

## 技术架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   React 18  │────▶│  Java 21    │────▶│  Python 3.11│
│   Frontend  │◀────│  Gateway    │◀────│  AI Service │
└─────────────┘     └─────────────┘     └─────────────┘
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    ▼                         ▼                         ▼
          ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┘
          │  Elasticsearch  │     │     Milvus      │     │      Neo4j      │
          │    (BM25)       │     │   (Vector)      │     │    (Graph)      │
          └─────────────────┘     └─────────────────┘     └─────────────────┘
```

## 快速开始

### 1. 启动基础设施

```bash
./scripts/up.sh
```

### 2. 访问服务

| 服务 | 地址 |
|------|------|
| Elasticsearch | http://localhost:9200 |
| Milvus | http://localhost:19530 |
| Neo4j | http://localhost:7474 |
| LangFuse | http://localhost:3001 |

### 3. 启动服务

```bash
# Python AI 服务
cd python && uv run python -m ai_service.main

# Java 后端
cd backend && mvn spring-boot:run
```

## 项目结构

```
ehs-interview/
├── python/           # Python AI 服务 (GraphRAG + Multi-Agent)
│   ├── ai_service/   # 核心 AI 逻辑
│   │   ├── graphrag/ # GraphRAG 三路召回
│   │   ├── agent/    # LangGraph Multi-Agent
│   │   └── evals/    # Ragas LLMOps 评估
│   └── tests/        # 单元测试
├── backend/          # Java Spring Cloud 后端
│   └── src/          # gRPC 网关 + REST API
├── frontend/         # React 管理后台
├── infra/            # Docker Compose 配置
├── scripts/          # 辅助脚本
└── docs/             # 文档
    ├── demo/         # 面试演示脚本
    └── api/          # API 接口文档
```

## 面试话题点

| 话题 | 说明 | 代码位置 |
|------|------|----------|
| GraphRAG | 三路召回 + RRF 融合 + BGE 重排序 | `python/ai_service/graphrag/` |
| Multi-Agent | LangGraph 状态机编排 | `python/ai_service/agent/` |
| LLMOps | Ragas 评估 + LangFuse Trace | `python/ai_service/evals/` |
| 异构架构 | Java + Python gRPC 通信 | `backend/src/` + `python/ai_service/grpc/` |
| 可观测性 | 全链路 Trace + 指标监控 | LangFuse Dashboard |

## 核心技术详解

### GraphRAG 三路召回

```
Query → [ES BM25] [Milvus Vector] [Neo4j Graph] → RRF 融合 → BGE Reranker → Top-K
```

- **Elasticsearch**: 关键词精确匹配
- **Milvus**: BGE-large-zh-v1.5 向量语义检索
- **Neo4j**: 实体关系图谱关联
- **RRF**: 倒数排名融合算法
- **BGE-Reranker**: 精排序提升精度

### Multi-Agent 状态机

```
PENDING → PERCEIVING → DECIDING → EXECUTING → COMPLETED → CLOSED
```

- **状态转移规则**: 严格单向流转
- **迭代计数器**: 防止无限循环（max_iterations=10）
- **LangGraph**: 状态图编排引擎

### LLMOps 质量门禁

| 指标 | 阈值 | 说明 |
|------|------|------|
| Faithfulness | ≥ 0.7 | 防幻觉 |
| Recall | ≥ 0.7 | 覆盖率 |
| Answer Relevance | ≥ 0.7 | 相关性 |

## 开发环境

- **Python**: 3.11+
- **Java**: 21+
- **Node.js**: 18+
- **Docker**: 24+

## 相关文档

- [面试演示脚本](docs/demo/面试演示脚本.md)
- [API 接口文档](docs/api/接口文档.md)
- [Python AI 服务](python/README.md)
- [Java 后端](backend/README.md)
