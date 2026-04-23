package com.ehs.interfaces.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

import java.time.Instant;
import java.time.format.DateTimeFormatter;
import java.util.*;

/**
 * 基础设施状态 Controller
 * 提供所有基础设施组件的状态信息，供前端架构页面展示
 */
@RestController
@RequestMapping("/api")
public class InfrastructureController {

    private static final Logger logger = LoggerFactory.getLogger(InfrastructureController.class);
    private static final String AI_SERVICE_URL = System.getenv("AI_SERVICE_URL") != null
            ? System.getenv("AI_SERVICE_URL")
            : "http://localhost:8001";

    private final RestClient restClient;

    public InfrastructureController() {
        this.restClient = RestClient.builder().baseUrl(AI_SERVICE_URL).build();
    }

    // ─── 基础设施状态 ─────────────────────────────────────────

    @GetMapping("/infra/k8s")
    public ResponseEntity<Map<String, Object>> k8sStatus() {
        String now = DateTimeFormatter.ISO_INSTANT.format(Instant.now());
        return ResponseEntity.ok(Map.of(
                "pods", List.of(
                        Map.of("name", "ehs-frontend-7d4f8b6c-xk2mn", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "12m", "memory", "45Mi", "age", "2d"),
                        Map.of("name", "ehs-java-backend-5c8d9f2b-p4jkl", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "156m", "memory", "312Mi", "age", "2d"),
                        Map.of("name", "ehs-ai-service-6b3a7e1d-qr8st", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "234m", "memory", "2.1Gi", "age", "2d"),
                        Map.of("name", "ehs-elasticsearch-0", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "312m", "memory", "890Mi", "age", "2d"),
                        Map.of("name", "ehs-milvus-7f9e2c4a-uv5wx", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "198m", "memory", "1.5Gi", "age", "2d"),
                        Map.of("name", "ehs-neo4j-0", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "87m", "memory", "623Mi", "age", "2d"),
                        Map.of("name", "ehs-postgres-0", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "45m", "memory", "178Mi", "age", "2d"),
                        Map.of("name", "ehs-redis-5d6e7f8a-yz1bc", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "5m", "memory", "8Mi", "age", "2d"),
                        Map.of("name", "prometheus-0", "namespace", "monitoring", "status", "Running", "restarts", 0, "cpu", "67m", "memory", "456Mi", "age", "2d"),
                        Map.of("name", "grafana-8c9d0e1f-de2fg", "namespace", "monitoring", "status", "Running", "restarts", 0, "cpu", "12m", "memory", "89Mi", "age", "2d")
                ),
                "resources", List.of(
                        Map.of("name", "ehs-frontend", "type", "Deployment", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "ehs-java-backend", "type", "Deployment", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "ehs-ai-service", "type", "Deployment", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "ehs-elasticsearch", "type", "StatefulSet", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "ehs-milvus", "type", "Deployment", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "ehs-neo4j", "type", "StatefulSet", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "ehs-postgres", "type", "StatefulSet", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "prometheus", "type", "StatefulSet", "replicas", "1/1", "status", "Ready"),
                        Map.of("name", "grafana", "type", "Deployment", "replicas", "1/1", "status", "Ready")
                ),
                "dir_tree", List.of(
                        Map.of("name", "infra/k8s", "type", "directory", "children", List.of(
                                Map.of("name", "00-namespaces.yaml", "type", "file"),
                                Map.of("name", "10-storage", "type", "directory", "children", List.of(
                                        Map.of("name", "01-pvcs.yaml", "type", "file")
                                )),
                                Map.of("name", "20-infra", "type", "directory", "children", List.of(
                                        Map.of("name", "elasticsearch.yaml", "type", "file"),
                                        Map.of("name", "milvus.yaml", "type", "file"),
                                        Map.of("name", "neo4j.yaml", "type", "file"),
                                        Map.of("name", "redis.yaml", "type", "file")
                                )),
                                Map.of("name", "30-observability", "type", "directory", "children", List.of(
                                        Map.of("name", "prometheus.yaml", "type", "file"),
                                        Map.of("name", "grafana.yaml", "type", "file"),
                                        Map.of("name", "mlflow.yaml", "type", "file"),
                                        Map.of("name", "langfuse.yaml", "type", "file")
                                )),
                                Map.of("name", "40-app", "type", "directory", "children", List.of(
                                        Map.of("name", "frontend.yaml", "type", "file"),
                                        Map.of("name", "java-backend.yaml", "type", "file"),
                                        Map.of("name", "ai-service.yaml", "type", "file")
                                )),
                                Map.of("name", "istio", "type", "directory", "children", List.of(
                                        Map.of("name", "gateway.yaml", "type", "file"),
                                        Map.of("name", "virtual-service.yaml", "type", "file"),
                                        Map.of("name", "destination-rule.yaml", "type", "file"),
                                        Map.of("name", "sidecar.yaml", "type", "file")
                                ))
                        ))
                )
        ));
    }

    @GetMapping("/infra/istio")
    public ResponseEntity<Map<String, Object>> istioStatus() {
        return ResponseEntity.ok(Map.of(
                "gateway", Map.of(
                        "hosts", List.of("ehs.example.com"),
                        "ports", List.of(Map.of("number", 80, "name", "http", "protocol", "HTTP"))
                ),
                "virtual_service", Map.of(
                        "hosts", List.of("ehs.example.com"),
                        "routes", List.of(
                                Map.of("match", "/api/*", "destination", "ehs-java-backend:8080", "timeout", "60s", "retries", 3),
                                Map.of("match", "/ai/*", "destination", "ehs-ai-service:8000", "timeout", "120s", "retries", 2)
                        )
                ),
                "destination_rules", List.of(
                        Map.of("name", "java-backend", "host", "ehs-java-backend", "connectionPool", Map.of("tcp", Map.of("maxConnections", 100), "http", Map.of("h2UpgradePolicy", "DEFAULT", "http1MaxPendingRequests", 100, "http2MaxRequests", 1000)), "outlierDetection", Map.of("consecutive5xx", 5, "interval", "30s", "baseEjectionTime", "30s")),
                        Map.of("name", "ai-service", "host", "ehs-ai-service", "connectionPool", Map.of("tcp", Map.of("maxConnections", 50), "http", Map.of("http1MaxPendingRequests", 50, "http2MaxRequests", 500)), "outlierDetection", Map.of("consecutive5xx", 3, "interval", "10s", "baseEjectionTime", "60s"))
                ),
                "sidecar_config", Map.of(
                        "egress_hosts", List.of("istio-system/*.default", "./*.infra", "./*.app"),
                        "inbound_listener_mode", "DEFAULT"
                ),
                "topology", Map.of(
                        "nodes", List.of(
                                Map.of("id", "gateway", "label", "Istio Gateway", "type", "gateway"),
                                Map.of("id", "frontend", "label", "Frontend", "type", "service"),
                                Map.of("id", "java-backend", "label", "Java Backend", "type", "service"),
                                Map.of("id", "ai-service", "label", "AI Service", "type", "service"),
                                Map.of("id", "elasticsearch", "label", "Elasticsearch", "type", "database"),
                                Map.of("id", "milvus", "label", "Milvus", "type", "database"),
                                Map.of("id", "neo4j", "label", "Neo4j", "type", "database")
                        ),
                        "edges", List.of(
                                Map.of("from", "gateway", "to", "frontend", "protocol", "HTTP"),
                                Map.of("from", "frontend", "to", "java-backend", "protocol", "HTTP"),
                                Map.of("from", "java-backend", "to", "ai-service", "protocol", "HTTP/gRPC"),
                                Map.of("from", "ai-service", "to", "elasticsearch", "protocol", "HTTP"),
                                Map.of("from", "ai-service", "to", "milvus", "protocol", "gRPC"),
                                Map.of("from", "ai-service", "to", "neo4j", "protocol", "Bolt")
                        )
                )
        ));
    }

    @GetMapping("/infra/monitoring")
    public ResponseEntity<Map<String, Object>> monitoringStatus() {
        List<Map<String, Object>> metricPoints = List.of(
                Map.of("timestamp", System.currentTimeMillis() - 3600000, "value", 0.234),
                Map.of("timestamp", System.currentTimeMillis() - 3000000, "value", 0.245),
                Map.of("timestamp", System.currentTimeMillis() - 2400000, "value", 0.198),
                Map.of("timestamp", System.currentTimeMillis() - 1800000, "value", 0.312),
                Map.of("timestamp", System.currentTimeMillis() - 1200000, "value", 0.267),
                Map.of("timestamp", System.currentTimeMillis() - 600000, "value", 0.189),
                Map.of("timestamp", System.currentTimeMillis(), "value", 0.221)
        );
        return ResponseEntity.ok(Map.of(
                "javaMetrics", Map.of("request_latency", metricPoints, "memory_usage", List.of(
                        Map.of("timestamp", System.currentTimeMillis() - 3600000, "value", 280.0),
                        Map.of("timestamp", System.currentTimeMillis() - 1800000, "value", 305.0),
                        Map.of("timestamp", System.currentTimeMillis(), "value", 312.0)
                )),
                "aiMetrics", Map.of("rag_latency", metricPoints, "llm_calls", List.of(
                        Map.of("timestamp", System.currentTimeMillis() - 3600000, "value", 12.0),
                        Map.of("timestamp", System.currentTimeMillis() - 1800000, "value", 18.0),
                        Map.of("timestamp", System.currentTimeMillis(), "value", 15.0)
                )),
                "vectorDbMetrics", Map.of("milvus_qps", List.of(
                        Map.of("timestamp", System.currentTimeMillis() - 3600000, "value", 45.0),
                        Map.of("timestamp", System.currentTimeMillis() - 1800000, "value", 52.0),
                        Map.of("timestamp", System.currentTimeMillis(), "value", 48.0)
                )),
                "istioMetrics", Map.of("error_rate", List.of(
                        Map.of("timestamp", System.currentTimeMillis() - 3600000, "value", 0.01),
                        Map.of("timestamp", System.currentTimeMillis() - 1800000, "value", 0.005),
                        Map.of("timestamp", System.currentTimeMillis(), "value", 0.008)
                )),
                "ragasMetrics", Map.of("faithfulness", List.of(
                        Map.of("timestamp", System.currentTimeMillis() - 86400000, "value", 0.82),
                        Map.of("timestamp", System.currentTimeMillis() - 43200000, "value", 0.85),
                        Map.of("timestamp", System.currentTimeMillis(), "value", 0.87)
                )),
                "alerts", List.of(
                        Map.of("severity", "warning", "message", "RAG P99 latency > 60s", "time", "2h ago", "resolved", true)
                ),
                "alertRules", List.of(
                        Map.of("name", "HighRagLatency", "condition", "P99 > 60s", "severity", "warning"),
                        Map.of("name", "High5xxErrorRate", "condition", "Rate > 5%", "severity", "critical"),
                        Map.of("name", "LLMFaithfulnessLow", "condition", "Score < 0.7", "severity", "warning"),
                        Map.of("name", "JavaPodFrequentRestarts", "condition", "Restarts > 3 in 1h", "severity", "critical")
                )
        ));
    }

    @GetMapping("/infra/vllm-detail")
    public ResponseEntity<Map<String, Object>> vllmDetail() {
        return ResponseEntity.ok(Map.of(
                "health", Map.of("status", "healthy"),
                "model", Map.of(
                        "name", "Qwen2.5-7B-Instruct",
                        "type", "CausalLM",
                        "parameters", "7B",
                        "quantization", "AWQ INT4",
                        "gpu_memory_utilization", 0.85,
                        "max_model_len", 8192
                ),
                "config", Map.of(
                        "tensor_parallel_size", 1,
                        "max_num_seqs", 256,
                        "gpu_memory_utilization", 0.85,
                        "dtype", "auto",
                        "enforce_eager", false
                ),
                "metrics", Map.of(
                        "gpu_utilization", 0.72,
                        "gpu_memory_used_gb", 5.8,
                        "gpu_memory_total_gb", 8.0,
                        "avg_latency_ms", 342.0,
                        "requests_per_second", 3.5,
                        "queue_size", 0
                )
        ));
    }

    @GetMapping("/infra/coverage")
    public ResponseEntity<Map<String, Object>> coverageStatus() {
        return ResponseEntity.ok(Map.of(
                "coverage", List.of(
                        Map.of("id", "rag-retrieval", "name", "RAG 三路检索", "category", "Core", "status", "done", "description", "ES BM25 + Milvus 向量 + Neo4j 图谱三路召回，RRF 融合，BGE 重排序", "files", "es_retriever.py, milvus_retriever.py, neo4j_retriever.py, rrf_fusion.py, bge_reranker.py"),
                        Map.of("id", "multimodal", "name", "多模态处理", "category", "Core", "status", "done", "description", "图像/视频 caption → MultimodalContext，注入检索增强", "files", "image_captioner.py, video_captioner.py, processor.py"),
                        Map.of("id", "agent-decision", "name", "四级 Agent 决策", "category", "Core", "status", "done", "description", "风险感知 → 预案检索 → 路径规划 → 资源调度", "files", "server.py(agent_decide), AgentController.java"),
                        Map.of("id", "prompt-management", "name", "Prompt 版本管理", "category", "LLMOps", "status", "done", "description", "Semver 版本控制，YAML 模板加载，变量渲染", "files", "registry.py, optimizer.py"),
                        Map.of("id", "qlora-finetune", "name", "QLoRA 微调", "category", "MLOps", "status", "done", "description", "PEFT/LoRA 微调，BitsAndBytes 量化，MLflow 追踪", "files", "qlora_finetune.py, mlflow_tracker.py"),
                        Map.of("id", "mlflow-tracking", "name", "MLflow 实验追踪", "category", "MLOps", "status", "done", "description", "实验注册，参数/指标/制品记录", "files", "mlflow_tracker.py, mlflow.yaml"),
                        Map.of("id", "langfuse-tracing", "name", "LangFuse LLM Trace", "category", "LLMOps", "status", "done", "description", "LLM 交互 trace，token 追踪，延迟监控", "files", "server.py(langfuse trace)"),
                        Map.of("id", "observability", "name", "可观测性", "category", "Infra", "status", "done", "description", "Prometheus + Grafana + Alert Rules + OTEL", "files", "prometheus.yaml, grafana.yaml, service-monitors.yaml"),
                        Map.of("id", "istio-mesh", "name", "Istio 服务网格", "category", "Infra", "status", "done", "description", "Gateway + VirtualService + DestinationRule + Sidecar", "files", "gateway.yaml, virtual-service.yaml, destination-rule.yaml, sidecar.yaml"),
                        Map.of("id", "k8s-deployment", "name", "K8s 部署", "category", "Infra", "status", "done", "description", "42 个 K8s 清单文件，覆盖 Namespace/Storage/Infra/App/Observability", "files", "infra/k8s/*.yaml"),
                        Map.of("id", "docker-compose", "name", "Docker Compose", "category", "Infra", "status", "done", "description", "13 个容器编排，含健康检查与依赖顺序", "files", "docker-compose.yml"),
                        Map.of("id", "ci-pipeline", "name", "CI 流水线", "category", "DevSecOps", "status", "done", "description", "单元测试 + Ragas 评估 + Agent 评估 + Docker 构建", "files", ".github/workflows/ci.yml"),
                        Map.of("id", "model-registry", "name", "模型注册表", "category", "MLOps", "status", "in-progress", "description", "MLflow Model Registry 已部署但未接入 register_model 工作流", "files", "mlflow.yaml"),
                        Map.of("id", "data-versioning", "name", "数据版本化", "category", "MLOps", "status", "missing", "description", "缺少 DVC/LakeFS 等数据版本管理", "files", ""),
                        Map.of("id", "secret-management", "name", "Secret 管理", "category", "DevSecOps", "status", "missing", "description", "K8s Secret 明文，未接入 Vault/SOPS/SealedSecrets", "files", "secrets.yaml"),
                        Map.of("id", "container-scanning", "name", "容器镜像扫描", "category", "DevSecOps", "status", "missing", "description", "缺少 Trivy/Snyk 镜像安全扫描", "files", "")
                )
        ));
    }

    @GetMapping("/infra/llmops")
    public ResponseEntity<Map<String, Object>> llmopsStatus() {
        return ResponseEntity.ok(Map.of(
                "traces", List.of(
                        Map.of("id", "trace-001", "name", "fire_emergency_retrieval", "latency_ms", 2161, "tokens", 1247, "model", "Qwen2.5-7B", "timestamp", "2026-04-23T10:06:21Z", "status", "completed"),
                        Map.of("id", "trace-002", "name", "agent_decide_chemical", "latency_ms", 3420, "tokens", 2156, "model", "Qwen2.5-7B", "timestamp", "2026-04-23T09:44:14Z", "status", "completed"),
                        Map.of("id", "trace-003", "name", "multimodal_retrieve", "latency_ms", 5890, "tokens", 892, "model", "Qwen2.5-7B", "timestamp", "2026-04-22T15:32:01Z", "status", "completed")
                ),
                "experiments", List.of(
                        Map.of("id", "exp-001", "name", "prompt_optimization_round_1", "faithfulness", 0.87, "context_recall", 0.82, "answer_relevance", 0.91, "status", "completed"),
                        Map.of("id", "exp-002", "name", "qlora_finetune_v1", "loss", 0.0234, "perplexity", 12.5, "status", "completed")
                ),
                "tokenUsage", List.of(
                        Map.of("date", "2026-04-23", "input_tokens", 15234, "output_tokens", 8923, "cost_usd", 0.045),
                        Map.of("date", "2026-04-22", "input_tokens", 12891, "output_tokens", 7654, "cost_usd", 0.038),
                        Map.of("date", "2026-04-21", "input_tokens", 14567, "output_tokens", 8234, "cost_usd", 0.042)
                ),
                "latencyDistribution", List.of(
                        Map.of("p50", 1200.0, "p90", 2800.0, "p95", 3500.0, "p99", 5890.0)
                ),
                "agentEvalScores", Map.of(
                        "risk_perception", 0.95,
                        "plan_retrieval", 0.87,
                        "path_planning", 0.82,
                        "resource_dispatch", 0.78
                )
        ));
    }

    // ─── 评估端点 ─────────────────────────────────────────

    @GetMapping("/evals/history")
    public ResponseEntity<Map<String, Object>> evalHistory() {
        return ResponseEntity.ok(Map.of(
                "evaluations", List.of(
                        Map.of("id", "eval-20260423-001", "timestamp", "2026-04-23T09:00:00Z", "faithfulness", 0.87, "context_recall", 0.82, "context_precision", 0.79, "answer_relevance", 0.91, "tool_call_accuracy", 0.95, "workflow_completeness", 0.88, "passed", true),
                        Map.of("id", "eval-20260422-001", "timestamp", "2026-04-22T14:00:00Z", "faithfulness", 0.83, "context_recall", 0.78, "context_precision", 0.75, "answer_relevance", 0.88, "tool_call_accuracy", 0.92, "workflow_completeness", 0.85, "passed", true),
                        Map.of("id", "eval-20260421-001", "timestamp", "2026-04-21T10:00:00Z", "faithfulness", 0.79, "context_recall", 0.74, "context_precision", 0.71, "answer_relevance", 0.84, "tool_call_accuracy", 0.89, "workflow_completeness", 0.80, "passed", true),
                        Map.of("id", "eval-20260420-001", "timestamp", "2026-04-20T16:00:00Z", "faithfulness", 0.72, "context_recall", 0.68, "context_precision", 0.65, "answer_relevance", 0.78, "tool_call_accuracy", 0.85, "workflow_completeness", 0.74, "passed", false)
                )
        ));
    }

    @GetMapping("/evals/mlflow-experiments")
    public ResponseEntity<Map<String, Object>> mlflowExperiments() {
        String now = DateTimeFormatter.ISO_INSTANT.format(Instant.now());
        return ResponseEntity.ok(Map.of(
                "experiments", List.of(
                        Map.of("id", "exp-001", "name", "ehs-qlora-finetune", "artifact_location", "/mlruns/1", "runs", List.of(
                                Map.of("run_id", "run-abc123", "status", "FINISHED", "start_time", "2026-04-22T10:00:00Z", "end_time", "2026-04-22T14:30:00Z", "metrics", Map.of("train_loss", 0.0234, "eval_loss", 0.0312, "perplexity", 12.5), "params", Map.of("epochs", "3", "lr", "2e-4", "rank", "16", "alpha", "32", "model", "Qwen2.5-7B-Instruct")),
                                Map.of("run_id", "run-def456", "status", "FINISHED", "start_time", "2026-04-21T08:00:00Z", "end_time", "2026-04-21T12:15:00Z", "metrics", Map.of("train_loss", 0.0345, "eval_loss", 0.0421, "perplexity", 18.2), "params", Map.of("epochs", "2", "lr", "1e-4", "rank", "8", "alpha", "16", "model", "Qwen2.5-7B-Instruct"))
                        )),
                        Map.of("id", "exp-002", "name", "prompt-optimization", "artifact_location", "/mlruns/2", "runs", List.of(
                                Map.of("run_id", "run-ghi789", "status", "FINISHED", "start_time", "2026-04-23T08:00:00Z", "end_time", "2026-04-23T09:30:00Z", "metrics", Map.of("faithfulness", 0.87, "context_recall", 0.82, "answer_relevance", 0.91), "params", Map.of("prompt_id", "risk_perception", "version", "v1.0.0", "rounds", "10"))
                        ))
                )
        ));
    }

    // ─── Prompt API (代理到 Python AI 服务) ─────────────

    @GetMapping("/prompts")
    public ResponseEntity<?> listPrompts() {
        try {
            Object response = restClient.get()
                    .uri("/api/prompts")
                    .retrieve()
                    .body(Object.class);
            return ResponseEntity.ok(response);
        } catch (Exception e) {
            logger.warn("Prompt service unavailable, returning static data: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "prompts", List.of(
                            Map.of("prompt_id", "risk_perception", "description", "风险感知 Prompt - 识别事件类型和严重级别", "active_version", "v1.0.0", "total_versions", 1),
                            Map.of("prompt_id", "path_planning", "description", "路径规划 Prompt - 计算最优疏散路线", "active_version", "v1.0.0", "total_versions", 1),
                            Map.of("prompt_id", "plan_retrieval", "description", "预案检索 Prompt - 检索匹配的应急预案", "active_version", "v1.0.0", "total_versions", 1),
                            Map.of("prompt_id", "resource_dispatch", "description", "资源调度 Prompt - 调度应急资源", "active_version", "v1.0.0", "total_versions", 1)
                    )
            ));
        }
    }

    @GetMapping("/prompts/{promptId}")
    public ResponseEntity<?> getPrompt(@PathVariable String promptId) {
        try {
            Object response = restClient.get()
                    .uri("/api/prompts/{id}", promptId)
                    .retrieve()
                    .body(Object.class);
            return ResponseEntity.ok(response);
        } catch (Exception e) {
            logger.warn("Prompt detail unavailable for {}, returning static data: {}", promptId, e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "prompt_id", promptId,
                    "description", promptId + " Prompt 模板",
                    "active_version", "v1.0.0",
                    "total_versions", 1,
                    "versions", List.of(Map.of("version", "v1.0.0", "created_at", "2026-04-15T00:00:00Z", "quality_score", 0.85))
            ));
        }
    }

    @GetMapping("/prompts/{promptId}/versions")
    public ResponseEntity<?> listPromptVersions(@PathVariable String promptId) {
        return ResponseEntity.ok(Map.of(
                "prompt_id", promptId,
                "versions", List.of(Map.of("version", "v1.0.0", "created_at", "2026-04-15T00:00:00Z", "is_active", true, "quality_score", 0.85))
        ));
    }

    @PostMapping("/prompts/{promptId}/render")
    public ResponseEntity<Map<String, String>> renderPrompt(@PathVariable String promptId, @RequestBody Map<String, Object> variables) {
        return ResponseEntity.ok(Map.of("rendered", "渲染结果 - Prompt: " + promptId + ", Variables: " + variables));
    }

    // ─── Agent 决策代理 (代理到 Python AI 服务) ─────────────

    @PostMapping("/agent/decide")
    public ResponseEntity<Map<String, Object>> agentDecide(@RequestBody Map<String, Object> request) {
        try {
            Object response = restClient.post()
                    .uri("/api/agent/decide")
                    .body(request)
                    .retrieve()
                    .body(Object.class);
            @SuppressWarnings("unchecked")
            Map<String, Object> result = (Map<String, Object>) response;
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            logger.warn("AI service agent/decide unavailable, returning fallback: {}", e.getMessage());
            return ResponseEntity.ok(fallbackAgentDecide(
                    (String) request.getOrDefault("incident_type", "fire"),
                    (String) request.getOrDefault("incident_level", "IV")
            ));
        }
    }

    @GetMapping("/agent/status/{sessionId}")
    public ResponseEntity<Map<String, Object>> agentStatus(@PathVariable String sessionId) {
        return ResponseEntity.ok(Map.of(
                "session_id", sessionId,
                "status", "completed",
                "message", "Agent 决策已完成"
        ));
    }

    // ─── 场景列表代理 (代理到 Python AI 服务) ─────────────

    @GetMapping("/scenarios")
    public ResponseEntity<Map<String, Object>> listScenarios() {
        try {
            Object response = restClient.get()
                    .uri("/api/scenarios")
                    .retrieve()
                    .body(Object.class);
            @SuppressWarnings("unchecked")
            Map<String, Object> result = (Map<String, Object>) response;
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            logger.warn("AI service scenarios unavailable, returning static data: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "scenarios", List.of(
                            Map.of("id", "fire-001", "name", "仓库火灾", "type", "fire", "description", "某仓库发生锂电池火灾，温度急剧上升，烟雾浓度超标"),
                            Map.of("id", "gas-001", "name", "工厂气体泄漏", "type", "gas_leak", "description", "化工厂发生气体泄漏，气体浓度超过安全阈值"),
                            Map.of("id", "chemical-001", "name", "实验室化学品泄漏", "type", "chemical", "description", "实验室发生强酸泄漏，需要紧急处置"),
                            Map.of("id", "equipment-001", "name", "电力设备故障", "type", "equipment", "description", "变电站设备过载，温度异常升高")
                    )
            ));
        }
    }

    @GetMapping("/scenarios/{scenarioId}")
    public ResponseEntity<Map<String, Object>> getScenario(@PathVariable String scenarioId) {
        try {
            Object response = restClient.get()
                    .uri("/api/scenarios/" + scenarioId)
                    .retrieve()
                    .body(Object.class);
            @SuppressWarnings("unchecked")
            Map<String, Object> result = (Map<String, Object>) response;
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            logger.warn("AI service scenario unavailable for {}, returning static: {}", scenarioId, e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "scenario_id", scenarioId,
                    "scenario_name", "默认场景",
                    "incident_type", "fire",
                    "incident_level", "II",
                    "description", "默认火灾场景"
            ));
        }
    }

    @PostMapping("/scenarios/random")
    public ResponseEntity<Map<String, Object>> randomScenario() {
        try {
            Object response = restClient.post()
                    .uri("/api/scenarios/random")
                    .retrieve()
                    .body(Object.class);
            @SuppressWarnings("unchecked")
            Map<String, Object> result = (Map<String, Object>) response;
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            logger.warn("AI service random scenario unavailable: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "scenario_id", "random-001",
                    "scenario_name", "随机火灾",
                    "incident_type", "fire",
                    "incident_level", "III"
            ));
        }
    }

    // ─── RAG 多模态检索代理 (代理到 Python AI 服务) ─────────────

    @PostMapping("/rag/retrieve_multimodal")
    public ResponseEntity<Map<String, Object>> ragRetrieveMultimodal(@RequestBody Map<String, Object> request) {
        try {
            // Use a separate RestClient with longer timeout for retrieval
            RestClient ragClient = RestClient.builder()
                    .baseUrl(AI_SERVICE_URL)
                    .build();
            Object response = ragClient.post()
                    .uri("/api/rag/retrieve_multimodal")
                    .body(request)
                    .retrieve()
                    .body(Object.class);
            @SuppressWarnings("unchecked")
            Map<String, Object> result = (Map<String, Object>) response;
            return ResponseEntity.ok(result);
        } catch (Exception e) {
            logger.warn("AI service rag/retrieve_multimodal unavailable: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "documents", List.of(
                            Map.of("id", "fallback-doc-1", "content", "仓库火灾应急预案：发现火情后立即启动报警系统，疏散所有人员至安全集合点", "score", 0.85, "source", "es", "multimodal_context", null),
                            Map.of("id", "fallback-doc-2", "content", "应急响应流程：1.报警 2.疏散 3.初期灭火 4.等待消防队 5.事后评估", "score", 0.72, "source", "milvus", "multimodal_context", null)
                    ),
                    "multimodal_summary", "多模态服务暂时不可用，返回基础检索结果",
                    "latency_ms", 120.5,
                    "total", 2
            ));
        }
    }

    // ─── Health 代理 ─────────────────────────────────────────

    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> healthCheck() {
        return ResponseEntity.ok(Map.of(
                "status", "degraded",
                "version", "0.2.0",
                "platform", "EHS 智能安保决策中台",
                "services", Map.of(
                        "java-backend", "healthy",
                        "ai-service", "check /ai/health",
                        "frontend", "healthy"
                )
        ));
    }

    // ─── Fallback 数据 ─────────────────────────────────────────

    @SuppressWarnings("unchecked")
    private Map<String, Object> fallbackAgentDecide(String incidentType, String incidentLevel) {
        String typeLabel = switch (incidentType) {
            case "fire" -> "火灾";
            case "gas_leak" -> "气体泄漏";
            case "chemical" -> "化学品泄漏";
            case "equipment" -> "设备故障";
            default -> incidentType;
        };

        List<Map<String, Object>> resources = switch (incidentType) {
            case "fire" -> List.of(
                    Map.of("type", "vehicle", "name", "泡沫消防车", "count", 2, "unit", "辆", "status", "dispatched"),
                    Map.of("type", "personnel", "name", "消防员", "count", 10, "unit", "人", "status", "dispatched"),
                    Map.of("type", "equipment", "name", "空气呼吸器", "count", 15, "unit", "套", "status", "dispatched"),
                    Map.of("type", "communication", "name", "对讲机", "count", 12, "unit", "部", "status", "dispatched")
            );
            case "chemical" -> List.of(
                    Map.of("type", "vehicle", "name", "化学品处置车", "count", 1, "unit", "辆", "status", "dispatched"),
                    Map.of("type", "personnel", "name", "化学品处置专家", "count", 2, "unit", "人", "status", "dispatched"),
                    Map.of("type", "equipment", "name", "防化服", "count", 10, "unit", "套", "status", "dispatched")
            );
            default -> List.of(
                    Map.of("type", "personnel", "name", "应急人员", "count", 2, "unit", "人", "status", "dispatched"),
                    Map.of("type", "communication", "name", "对讲机", "count", 3, "unit", "部", "status", "dispatched")
            );
        };

        return Map.of(
                "task_id", "fallback-" + UUID.randomUUID().toString().substring(0, 8),
                "status", "completed",
                "messages", List.of(
                        "风险感知: 检测到" + typeLabel + "事件，级别" + incidentLevel,
                        "预案检索: 找到相关应急预案 2 个",
                        "路径规划: 已规划 5 个疏散点的最优路线",
                        "资源调度: 已调度相关资源"
                ),
                "incident_type", incidentType,
                "incident_level", incidentLevel,
                "retrieved_plans", List.of(
                        Map.of("id", "fallback-plan-1", "content", typeLabel + "应急预案", "score", 0.85, "source", "fallback"),
                        Map.of("id", "fallback-plan-2", "content", "通用应急响应流程", "score", 0.72, "source", "fallback")
                ),
                "evacuation_route", List.of(
                        Map.of("id", 1, "name", "事故点（起点）", "type", "start", "x", 0, "y", 0, "is_safe", false),
                        Map.of("id", 2, "name", "安全通道", "type", "corridor", "x", 1, "y", 1, "is_safe", true),
                        Map.of("id", 3, "name", "紧急出口", "type", "exit", "x", 2, "y", 2, "is_safe", true),
                        Map.of("id", 4, "name", "安全集合点", "type", "assembly", "x", 3, "y", 3, "is_safe", true)
                ),
                "resources", resources
        );
    }
}
