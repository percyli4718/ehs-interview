# EHS COLA + DDD 六边形架构说明

## 架构分层总览

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户接口层                               │
│                    (Interfaces Layer)                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │ Controller  │  │    DTO      │  │  Assembler  │             │
│  │  - AgentController       │  │  - DocumentDTO                 │
│  │  - ScenarioController    │  │  - RetrieveResultDTO          │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                         应用层                                   │
│                    (Application Layer)                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │   Command   │  │    Query    │  │  Service    │             │
│  │  - KnowledgeIngestCommand  │  │  - KnowledgeApplication     │
│  │  - AgentExecuteCommand   │  │    Service                     │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                         领域层                                   │
│                      (Domain Layer)                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │    Model    │  │  Repository │  │   Service   │             │
│  │  - Document │  │  - Document │  │  - Document │             │
│  │  - KnowledgeGraph          │  │    Repository │    DomainService  │
│  │  - DocumentId/GraphId      │  │  - Knowledge  │             │
│  │  (Entity + Value Object)   │  │    GraphRepo  │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
│                                                                  │
│  ←←←←←←←←←←←←←←←←←← 核心业务逻辑 →←←←←←←←←←←←←←←←←←              │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      基础设施层                                  │
│                   (Infrastructure Layer)                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │
│  │  Repository │  │  Persistence│  │   Gateway   │             │
│  │    Impl     │  │             │  │             │
│  │  - Document │  │  - ES       │  │  - GraphRAG │             │
│  │    RepositoryImpl        │  │  - Milvus   │  │    Service  │             │
│  │  - KnowledgeGraphRepoImpl│  │  - Neo4j    │  │  - gRPC     │             │
│  │             │  │  - PostgreSQL │  │    Client   │             │
│  └─────────────┘  └─────────────┘  └─────────────┘             │
└─────────────────────────────────────────────────────────────────┘
```

---

## 依赖规则（整洁架构核心）

```
Interfaces → Application → Domain ← Infrastructure
                                    ↑
                                    └── 依赖倒置
```

**关键设计原则**：

1. **依赖指向内部** - 外层依赖内层，内层不依赖外层
2. **领域层是核心** - 业务逻辑在领域层，不依赖任何框架
3. **依赖倒置** - 基础设施层依赖领域层定义的接口（Repository）

---

## 各层职责

### 1. 用户接口层 (Interfaces)

**职责**：处理用户输入，转换为应用层可理解的 Command/Query

**包含**：
- `Controller` - REST API 入口
- `DTO` - 数据传输对象
- `Assembler` - DTO ↔ Domain 转换

**示例**：
```java
// AgentController.java
@RestController
@RequestMapping("/api/agent")
public class AgentController {
    @PostMapping("/decide")
    public ResponseEntity<Map<String, Object>> decide(@RequestBody Map<String, Object> request) {
        // 处理 HTTP 请求，调用应用服务
    }
}
```

---

### 2. 应用层 (Application)

**职责**：协调领域对象完成业务任务，不含业务逻辑

**包含**：
- `Command` - 写操作命令
- `Query` - 读操作查询
- `ApplicationService` - 应用服务

**示例**：
```java
// KnowledgeApplicationService.java
public class KnowledgeApplicationService {
    private final DocumentDomainService domainService;
    private final GraphRAGService graphRAGService;

    public DocumentDTO ingest(KnowledgeIngestCommand command) {
        // 协调领域对象完成任务
        Document document = domainService.ingestDocument(...);
        return toDTO(document);
    }
}
```

---

### 3. 领域层 (Domain) ★ 核心

**职责**：纯业务逻辑，不依赖任何框架

**包含**：
- `Model` - 实体 (Entity) + 值对象 (Value Object)
- `Repository` - 仓储接口（不是实现）
- `DomainService` - 领域服务

**示例**：
```java
// Document.java - Entity
public class Document {
    private final DocumentId id;      // 值对象
    private final String title;
    private final String content;
    private final DocumentType type;  // Enum
    private final List<Chunk> chunks; // Value Object
}

// DocumentRepository.java - Interface
public interface DocumentRepository {
    Optional<Document> findById(DocumentId id);
    Document save(Document document);
    void deleteById(DocumentId id);
}
```

---

### 4. 基础设施层 (Infrastructure)

**职责**：技术实现细节，依赖领域层定义的接口

**包含**：
- `RepositoryImpl` - 仓储实现
- `Persistence` - 数据持久化（ES/Milvus/Neo4j）
- `Gateway` - 外部服务网关（gRPC Client）

**示例**：
```java
// DocumentRepositoryImpl.java
@Repository
public class DocumentRepositoryImpl implements DocumentRepository {
    private final Map<DocumentId, Document> storage = new ConcurrentHashMap<>();

    @Override
    public Optional<Document> findById(DocumentId id) {
        return Optional.ofNullable(storage.get(id));
    }

    @Override
    public Document save(Document document) {
        // 保存逻辑
    }
}
```

---

## Bounded Context 划分

```
┌─────────────────────────────────────────────────────────┐
│                    知识检索上下文                        │
│  - Document, KnowledgeGraph (领域模型)                   │
│  - DocumentRepository, KnowledgeGraphRepository         │
│  - KnowledgeApplicationService                          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    事件处置上下文                        │
│  - Incident, AgentState (领域模型)                       │
│  - AgentRepository                                       │
│  - AgentApplicationService                               │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│                    资源调度上下文                        │
│  - Resource, DispatchPlan (领域模型)                     │
│  - ResourceRepository                                    │
│  - ResourceApplicationService                            │
└─────────────────────────────────────────────────────────┘
```

---

## 代码文件清单

### 领域层 (Domain)
```
src/main/java/com/ehs/domain/
├── model/
│   ├── Document.java              # 文档实体
│   ├── DocumentId.java            # 文档 ID 值对象
│   ├── KnowledgeGraph.java        # 知识图谱实体
│   ├── GraphId.java               # 图谱 ID 值对象
│   └── package-info.java          # 包说明
├── repository/
│   ├── DocumentRepository.java    # 文档仓储接口
│   ├── KnowledgeGraphRepository.java # 图谱仓储接口
│   └── package-info.java
└── service/
    ├── DocumentDomainService.java # 文档领域服务
    └── package-info.java
```

### 应用层 (Application)
```
src/main/java/com/ehs/application/
├── command/
│   ├── KnowledgeIngestCommand.java
│   ├── AgentExecuteCommand.java
│   └── package-info.java
├── query/
│   ├── KnowledgeRetrieveQuery.java
│   └── package-info.java
└── service/
    ├── KnowledgeApplicationService.java
    ├── AgentApplicationService.java
    └── package-info.java
```

### 用户接口层 (Interfaces)
```
src/main/java/com/ehs/interfaces/
├── controller/
│   ├── AgentController.java       # Agent 决策 API
│   ├── ScenarioController.java    # 场景演示 API
│   └── KnowledgeController.java   # 知识管理 API
├── dto/
│   ├── DocumentDTO.java
│   ├── RetrieveResultDTO.java
│   └── AgentResponseDTO.java
└── assembler/
    ├── DocumentAssembler.java
    └── package-info.java
```

### 基础设施层 (Infrastructure)
```
src/main/java/com/ehs/infrastructure/
├── repository/
│   ├── DocumentRepositoryImpl.java
│   ├── KnowledgeGraphRepositoryImpl.java
│   └── package-info.java
├── persistence/
│   ├── elasticsearch/
│   │   └── EsDocumentMapper.java
│   ├── milvus/
│   │   └── MilvusVectorMapper.java
│   └── neo4j/
│       └── Neo4jEntityMapper.java
└── gateway/
    ├── GraphRAGService.java       # GraphRAG 网关接口
    ├── GraphRAGServiceGrpc.java   # gRPC 实现
    └── package-info.java
```

---

## 面试讲解要点

### 1. 为什么用 COLA+DDD？

> "EHS 是复杂企业系统，需要清晰的架构边界。COLA 提供分层规范，DDD 提供领域建模方法，六边形架构确保依赖指向正确。"

### 2. 依赖倒置如何体现？

> "领域层定义 Repository 接口，基础设施层实现 Repository。这样领域逻辑不依赖具体技术实现，可以方便切换 ES/Milvus/Neo4j。"

### 3. Bounded Context 如何划分？

> "按业务能力划分：知识检索、事件处置、资源调度。每个上下文有独立的领域模型，上下文之间通过应用服务交互。"

### 4. 实体与值对象的区别？

> "实体有唯一标识（如 Document 有 DocumentId），值对象通过属性值判断相等性（如 DocumentId、Chunk）。"

---

*本架构文档配合代码使用，所有代码位置可追溯至 `backend/src/main/java/com/ehs/`*
