# EHS Java 后端服务

> Spring Cloud Gateway + gRPC 异构架构网关

## 技术栈

| 组件 | 版本 | 说明 |
|------|------|------|
| Java | 21 | LTS 版本 |
| Spring Boot | 3.2.0 | 核心框架 |
| Spring Cloud Gateway | 2023.0.0 | API 网关 |
| gRPC | 3.1.0.RELEASE | Python 服务通信 |
| Lombok | - | 代码简化 |

## 架构设计

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   React 18  │────▶│  Java 21    │────▶│  Python 3.11│
│   Frontend  │◀────│  Gateway    │◀────│  AI Service │
└─────────────┘     └─────────────┘     └─────────────┘
```

## 模块结构

```
backend/
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/ehs/
│   │   │       ├── EhsApplication.java      # 启动类
│   │   │       ├── controller/              # REST 控制器
│   │   │       │   ├── RagController.java   # RAG 检索接口
│   │   │       │   ├── AgentController.java # Agent 执行接口
│   │   │       │   └── EvalsController.java # 评估接口
│   │   │       ├── service/                 # 业务逻辑
│   │   │       │   ├── RagService.java      # RAG 服务
│   │   │       │   ├── AgentService.java    # Agent 服务
│   │   │       │   └── EvalsService.java    # 评估服务
│   │   │       ├── grpc/                    # gRPC 客户端
│   │   │       │   ├── AiServiceClient.java # AI 服务客户端
│   │   │       │   └── ...
│   │   │       └── config/                  # 配置类
│   │   │           ├── GrpcConfig.java      # gRPC 配置
│   │   │           └── GatewayConfig.java   # 网关配置
│   │   └── resources/
│   │       ├── application.yml              # 应用配置
│   │       └── proto/                       # Proto 文件
│   └── test/
│       └── java/
│           └── com/ehs/
│               └── EhsApplicationTests.java # 测试类
├── pom.xml
└── README.md
```

## 快速开始

### 环境要求

- JDK 21+
- Maven 3.8+

### 安装依赖

```bash
cd backend

# 使用 Maven Wrapper（推荐）
./mvnw install

# 或使用系统 Maven
mvn install
```

### 启动服务

```bash
# 开发模式
mvn spring-boot:run

# 或打包后运行
mvn package
java -jar target/ehs-backend-0.0.1-SNAPSHOT.jar
```

### 配置说明

```yaml
# application.yml
server:
  port: 8080

spring:
  cloud:
    gateway:
      routes:
        - id: python-ai-service
          uri: http://localhost:8000
          predicates:
            - Path=/api/ai/**

grpc:
  client:
    ai-service:
      address: static://localhost:50051
      negotiation-type: plaintext
```

## 核心服务

### 1. RAG 检索服务

#### Controller

```java
@RestController
@RequestMapping("/api/rag")
public class RagController {
    
    @Autowired
    private RagService ragService;
    
    @PostMapping("/retrieve")
    public ResponseEntity<RetrieveResponse> retrieve(
            @RequestBody RetrieveRequest request) {
        return ResponseEntity.ok(ragService.retrieve(request));
    }
    
    @PostMapping("/ingest")
    public ResponseEntity<IngestResponse> ingest(
            @RequestBody IngestRequest request) {
        return ResponseEntity.ok(ragService.ingest(request));
    }
}
```

#### Service

```java
@Service
public class RagService {
    
    @Autowired
    private AiServiceGrpcClient aiServiceClient;
    
    public RetrieveResponse retrieve(RetrieveRequest request) {
        // 调用 Python gRPC 服务
        RetrieveRequest grpcRequest = convertToGrpc(request);
        RetrieveResponse grpcResponse = aiServiceClient.retrieve(grpcRequest);
        return convertFromGrpc(grpcResponse);
    }
}
```

#### Request/Response

```java
@Data
public class RetrieveRequest {
    private String query;
    private int topK = 10;
    private List<String> sources = Arrays.asList("es", "milvus", "neo4j");
    private boolean rerank = true;
}

@Data
public class RetrieveResponse {
    private List<Document> documents;
    private int latencyMs;
    private Map<String, Integer> sourceCounts;
}

@Data
public class Document {
    private String id;
    private String content;
    private double score;
    private String source;
    private Map<String, Object> metadata;
}
```

---

### 2. Agent 执行服务

#### Controller

```java
@RestController
@RequestMapping("/api/agent")
public class AgentController {
    
    @Autowired
    private AgentService agentService;
    
    @PostMapping("/execute")
    public ResponseEntity<ExecuteResponse> execute(
            @RequestBody ExecuteRequest request) {
        return ResponseEntity.ok(agentService.execute(request));
    }
    
    @GetMapping("/task/{taskId}")
    public ResponseEntity<TaskStatus> getTaskStatus(
            @PathVariable String taskId) {
        return ResponseEntity.ok(agentService.getTaskStatus(taskId));
    }
}
```

#### 状态枚举

```java
public enum AgentStatus {
    PENDING,
    PERCEIVING,
    DECIDING,
    EXECUTING,
    COMPLETED,
    CLOSED
}
```

---

### 3. LLMOps 评估服务

#### Controller

```java
@RestController
@RequestMapping("/api/evals")
public class EvalsController {
    
    @Autowired
    private EvalsService evalsService;
    
    @PostMapping("/evaluate")
    public ResponseEntity<EvaluationResponse> evaluate(
            @RequestBody EvaluationRequest request) {
        return ResponseEntity.ok(evalsService.evaluate(request));
    }
    
    @GetMapping("/report/{taskId}")
    public ResponseEntity<EvaluationReport> getReport(
            @PathVariable String taskId) {
        return ResponseEntity.ok(evalsService.getReport(taskId));
    }
}
```

#### 评估结果

```java
@Data
public class EvaluationResponse {
    private double faithfulness;
    private double recall;
    private double answerRelevance;
    private boolean passed;
    private Map<String, MetricDetail> details;
}

@Data
public class MetricDetail {
    private double score;
    private double threshold;
    private boolean passed;
    private String explanation;
}
```

---

## gRPC 通信

### Proto 定义

```protobuf
// proto/ai_service.proto
syntax = "proto3";

package ai;

service AiService {
  rpc Retrieve(RetrieveRequest) returns (RetrieveResponse);
  rpc Execute(ExecuteRequest) returns (ExecuteResponse);
  rpc Evaluate(EvaluateRequest) returns (EvaluateResponse);
}

message RetrieveRequest {
  string query = 1;
  int32 top_k = 2;
  repeated string sources = 3;
}

message RetrieveResponse {
  repeated Document documents = 1;
  int32 latency_ms = 2;
  map<string, int32> source_counts = 3;
}

message Document {
  string id = 1;
  string content = 2;
  double score = 3;
  string source = 4;
  map<string, string> metadata = 5;
}
```

### gRPC 客户端

```java
@GrpcClient("ai-service")
public interface AiServiceGrpcClient {
    
    @GrpcMethod("AiService", "Retrieve")
    RetrieveResponse retrieve(RetrieveRequest request);
    
    @GrpcMethod("AiService", "Execute")
    ExecuteResponse execute(ExecuteRequest request);
    
    @GrpcMethod("AiService", "Evaluate")
    EvaluateResponse evaluate(EvaluateRequest request);
}
```

---

## 网关配置

### 路由配置

```java
@Configuration
public class GatewayConfig {
    
    @Bean
    public RouteLocator customRouteLocator(RouteLocatorBuilder builder) {
        return builder.routes()
            .route("rag-route", r -> r
                .path("/api/rag/**")
                .uri("lb://python-ai-service"))
            .route("agent-route", r -> r
                .path("/api/agent/**")
                .uri("lb://python-ai-service"))
            .route("evals-route", r -> r
                .path("/api/evals/**")
                .uri("lb://python-ai-service"))
            .build();
    }
}
```

### 超时配置

```yaml
spring:
  cloud:
    gateway:
      httpclient:
        connect-timeout: 5000
        response-timeout: 30s
```

### 熔断降级

```java
@Bean
public Customizer<ReactiveResilience4JCircuitBreakerFactory> defaultCustomizer() {
    return factory -> factory.configureDefault(id -> new Resilience4JConfigBuilder(id)
        .circuitBreakerConfig(CircuitBreakerConfig.ofDefaults())
        .build());
}
```

---

## 测试

### 单元测试

```java
@SpringBootTest
class RagServiceTest {
    
    @Autowired
    private RagService ragService;
    
    @Test
    void testRetrieve() {
        RetrieveRequest request = new RetrieveRequest();
        request.setQuery("消防安全");
        request.setTopK(5);
        
        RetrieveResponse response = ragService.retrieve(request);
        
        assertNotNull(response);
        assertTrue(response.getDocuments().size() <= 5);
    }
}
```

### 集成测试

```java
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureWebTestClient
class ApiIntegrationTest {
    
    @Autowired
    private WebTestClient webTestClient;
    
    @Test
    void testRagRetrieve() {
        webTestClient.post()
            .uri("/api/rag/retrieve")
            .bodyValue(new RetrieveRequest())
            .exchange()
            .expectStatus().isOk()
            .expectBody(RetrieveResponse.class);
    }
}
```

### 运行测试

```bash
# 运行所有测试
mvn test

# 运行特定测试
mvn test -Dtest=RagServiceTest

# 带覆盖率
mvn test jacoco:report
```

---

## 依赖说明

```xml
<!-- 核心依赖 -->
<dependencies>
    <!-- Spring Boot -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-webflux</artifactId>
    </dependency>
    
    <!-- Spring Cloud Gateway -->
    <dependency>
        <groupId>org.springframework.cloud</groupId>
        <artifactId>spring-cloud-starter-gateway</artifactId>
    </dependency>
    
    <!-- gRPC Client -->
    <dependency>
        <groupId>net.devh</groupId>
        <artifactId>grpc-client-spring-boot-starter</artifactId>
        <version>3.1.0.RELEASE</version>
    </dependency>
    
    <!-- Validation -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-validation</artifactId>
    </dependency>
</dependencies>
```

---

## 健康检查

### 端点

```bash
curl http://localhost:8080/health
```

### 响应

```json
{
  "status": "UP",
  "services": {
    "elasticsearch": "UP",
    "milvus": "UP",
    "neo4j": "UP",
    "langfuse": "UP",
    "python-ai-service": "UP"
  }
}
```

---

## 性能优化

### 连接池配置

```yaml
grpc:
  client:
    ai-service:
      max-inbound-message-size: 10MB
      keep-alive-time: 30s
      keep-alive-timeout: 5s
```

### 缓存配置

```java
@Configuration
@EnableCaching
public class CacheConfig {
    
    @Bean
    public CacheManager cacheManager() {
        return new ConcurrentMapCacheManager("rag-results", "agent-states");
    }
}
```

---

## 常见问题

### Q: 如何添加新的 API 端点？

```java
// 1. 添加 Controller 方法
@RestController
@RequestMapping("/api/new-feature")
public class NewFeatureController {
    
    @PostMapping("/process")
    public ResponseEntity<ProcessResponse> process(
            @RequestBody ProcessRequest request) {
        ...
    }
}

// 2. 添加 Service 层
@Service
public class NewFeatureService {
    ...
}

// 3. 添加 gRPC 调用（如需）
@GrpcClient("ai-service")
private NewFeatureGrpcClient newFeatureClient;
```

### Q: 如何处理 gRPC 超时？

```java
@Bean
public GrpcChannelFactory channelFactory() {
    return new DefaultGrpcChannelFactory(
        builder -> builder
            .maxInboundMessageSize(10 * 1024 * 1024)
            .keepAliveTime(30, TimeUnit.SECONDS)
            .keepAliveTimeout(5, TimeUnit.SECONDS)
    );
}
```

### Q: 如何配置日志？

```yaml
logging:
  level:
    com.ehs: DEBUG
    io.grpc: INFO
    org.springframework.cloud.gateway: DEBUG
```

---

## 相关文件

- [API 接口文档](../docs/api/接口文档.md)
- [Python AI 服务](../python/README.md)
- [项目主 README](../README.md)
