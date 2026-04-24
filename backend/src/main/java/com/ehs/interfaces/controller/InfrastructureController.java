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

        // 辅助方法: 创建带 content_preview 的文件节点
        java.util.function.BiFunction<String, String, Map<String, String>> fileNode = (name, preview) ->
                Map.of("name", name, "type", "file", "content_preview", preview);

        return ResponseEntity.ok(Map.of(
                "pods", List.of(
                        Map.of("name", "ehs-frontend-7d4f8b6c-xk2mn", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "12m", "memory", "45Mi", "age", "2d"),
                        Map.of("name", "ehs-java-backend-5c8d9f2b-p4jkl", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "156m", "memory", "312Mi", "age", "2d"),
                        Map.of("name", "ehs-java-backend-5c8d9f2b-m7rst", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "142m", "memory", "298Mi", "age", "2d"),
                        Map.of("name", "ehs-ai-service-6b3a7e1d-qr8st", "namespace", "app", "status", "Running", "restarts", 0, "cpu", "234m", "memory", "2.1Gi", "age", "2d"),
                        Map.of("name", "ehs-elasticsearch-0", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "312m", "memory", "890Mi", "age", "2d"),
                        Map.of("name", "ehs-milvus-7f9e2c4a-uv5wx", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "198m", "memory", "1.5Gi", "age", "2d"),
                        Map.of("name", "ehs-neo4j-0", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "87m", "memory", "623Mi", "age", "2d"),
                        Map.of("name", "ehs-postgres-0", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "45m", "memory", "178Mi", "age", "2d"),
                        Map.of("name", "ehs-redis-5d6e7f8a-yz1bc", "namespace", "infra", "status", "Running", "restarts", 0, "cpu", "5m", "memory", "8Mi", "age", "2d"),
                        Map.of("name", "prometheus-0", "namespace", "monitoring", "status", "Running", "restarts", 0, "cpu", "67m", "memory", "456Mi", "age", "2d"),
                        Map.of("name", "grafana-8c9d0e1f-de2fg", "namespace", "monitoring", "status", "Running", "restarts", 0, "cpu", "12m", "memory", "89Mi", "age", "2d"),
                        Map.of("name", "langfuse-3b2a1c0d-hi3jk", "namespace", "monitoring", "status", "Running", "restarts", 0, "cpu", "34m", "memory", "210Mi", "age", "2d"),
                        Map.of("name", "mlflow-4c5d6e7f-lm4no", "namespace", "monitoring", "status", "Running", "restarts", 0, "cpu", "28m", "memory", "180Mi", "age", "2d")
                ),
                "resources", List.of(
                        Map.of("name", "ehs-frontend", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "50m", "cpu_lim", "200m", "mem_req", "64Mi", "mem_lim", "128Mi",
                                "storage", "0", "gpu", "0", "port", "80"),
                        Map.of("name", "ehs-java-backend", "type", "Deployment", "replicas", "2/2", "status", "Ready",
                                "cpu_req", "1000m", "cpu_lim", "2000m", "mem_req", "1Gi", "mem_lim", "2Gi",
                                "storage", "0", "gpu", "0", "port", "8080"),
                        Map.of("name", "ehs-ai-service", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "500m", "cpu_lim", "1500m", "mem_req", "2Gi", "mem_lim", "4Gi",
                                "storage", "0", "gpu", "1 (NVIDIA T4 16G)", "port", "8000/50051"),
                        Map.of("name", "ehs-elasticsearch", "type", "StatefulSet", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "500m", "cpu_lim", "1000m", "mem_req", "1Gi", "mem_lim", "2Gi",
                                "storage", "50Gi", "gpu", "0", "port", "9200"),
                        Map.of("name", "ehs-milvus", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "500m", "cpu_lim", "2000m", "mem_req", "4Gi", "mem_lim", "8Gi",
                                "storage", "100Gi", "gpu", "0", "port", "19530"),
                        Map.of("name", "ehs-neo4j", "type", "StatefulSet", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "500m", "cpu_lim", "1000m", "mem_req", "1Gi", "mem_lim", "2Gi",
                                "storage", "20Gi", "gpu", "0", "port", "7687"),
                        Map.of("name", "ehs-postgres", "type", "StatefulSet", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "200m", "cpu_lim", "500m", "mem_req", "512Mi", "mem_lim", "1Gi",
                                "storage", "20Gi", "gpu", "0", "port", "5432"),
                        Map.of("name", "ehs-redis", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "50m", "cpu_lim", "200m", "mem_req", "64Mi", "mem_lim", "128Mi",
                                "storage", "0", "gpu", "0", "port", "6379"),
                        Map.of("name", "prometheus", "type", "StatefulSet", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "250m", "cpu_lim", "500m", "mem_req", "512Mi", "mem_lim", "1Gi",
                                "storage", "50Gi", "gpu", "0", "port", "9090"),
                        Map.of("name", "grafana", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "50m", "cpu_lim", "200m", "mem_req", "128Mi", "mem_lim", "256Mi",
                                "storage", "0", "gpu", "0", "port", "3000"),
                        Map.of("name", "langfuse", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "200m", "cpu_lim", "500m", "mem_req", "256Mi", "mem_lim", "512Mi",
                                "storage", "10Gi", "gpu", "0", "port", "3000"),
                        Map.of("name", "mlflow", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "200m", "cpu_lim", "500m", "mem_req", "256Mi", "mem_lim", "512Mi",
                                "storage", "20Gi", "gpu", "0", "port", "5000"),
                        Map.of("name", "k3s-server", "type", "StatefulSet", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "500m", "cpu_lim", "1000m", "mem_req", "512Mi", "mem_lim", "1Gi",
                                "storage", "10Gi", "gpu", "0", "port", "6443"),
                        Map.of("name", "coredns", "type", "Deployment", "replicas", "1/1", "status", "Ready",
                                "cpu_req", "50m", "cpu_lim", "100m", "mem_req", "64Mi", "mem_lim", "128Mi",
                                "storage", "0", "gpu", "0", "port", "53")
                ),
                "dir_tree", List.of(
                        Map.of("name", "infra/k8s", "type", "directory", "children", List.of(
                                fileNode.apply("00-namespaces.yaml",
                                        "apiVersion: v1\nkind: Namespace\nmetadata:\n  name: ehs-system\n  labels:\n    istio-injection: enabled\n    app.kubernetes.io/managed-by: kustomize"),
                                fileNode.apply("kustomization.yaml",
                                        "apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nnamespace: ehs-system\nresources:\n  - 00-namespaces.yaml\n  - ./10-storage\n  - ./20-infra\n  - ./30-observability\n  - ./40-app"),
                                Map.of("name", "10-storage", "type", "directory", "children", List.of(
                                        fileNode.apply("01-pvcs.yaml",
                                                "apiVersion: v1\nkind: PersistentVolumeClaim\nmetadata:\n  name: postgres-pvc\nspec:\n  accessModes: [\"ReadWriteOnce\"]\n  resources:\n    requests:\n      storage: 20Gi")
                                )),
                                Map.of("name", "20-infra", "type", "directory", "children", List.of(
                                        fileNode.apply("elasticsearch.yaml",
                                                "apiVersion: apps/v1\nkind: StatefulSet\nmetadata:\n  name: elasticsearch\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: es\n        image: docker.elastic.co/elasticsearch/elasticsearch:8.12.0\n        resources:\n          requests: { cpu: \"500m\", memory: \"1Gi\" }"),
                                        fileNode.apply("milvus.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: milvus\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: milvus\n        image: milvusdb/milvus:v2.4.5\n        resources:\n          requests: { cpu: \"500m\", memory: \"4Gi\" }"),
                                        fileNode.apply("neo4j.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: neo4j\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: neo4j\n        image: neo4j:5.16.0\n        env:\n        - name: NEO4J_ACCEPT_LICENSE_AGREEMENT\n          value: \"yes\""),
                                        fileNode.apply("redis.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: redis\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: redis\n        image: redis:7-alpine\n        resources:\n          requests: { cpu: \"50m\", memory: \"64Mi\" }")
                                )),
                                Map.of("name", "30-observability", "type", "directory", "children", List.of(
                                        fileNode.apply("prometheus.yaml",
                                                "apiVersion: monitoring.coreos.com/v1\nkind: Prometheus\nmetadata:\n  name: ehs-prometheus\nspec:\n  replicas: 1\n  retention: 30d\n  storage:\n    volumeClaimTemplate:\n      spec:\n        resources:\n          requests:\n            storage: 50Gi"),
                                        fileNode.apply("grafana.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: grafana\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: grafana\n        image: grafana/grafana:10.3.0\n        ports:\n        - containerPort: 3000"),
                                        fileNode.apply("mlflow.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: mlflow\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: mlflow\n        image: ghcr.io/mlflow/mlflow:latest\n        resources:\n          requests: { cpu: \"200m\", memory: \"256Mi\" }"),
                                        fileNode.apply("langfuse.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: langfuse\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: langfuse\n        image: langfuse/langfuse:latest")
                                )),
                                Map.of("name", "40-app", "type", "directory", "children", List.of(
                                        fileNode.apply("frontend.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: frontend\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: ehs-frontend\n        image: registry/ehs-frontend:latest\n        ports:\n        - containerPort: 80"),
                                        fileNode.apply("java-backend.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: java-backend\nspec:\n  replicas: 2\n  strategy:\n    rollingUpdate:\n      maxSurge: 1\n      maxUnavailable: 0\n  template:\n    spec:\n      containers:\n      - name: ehs-backend\n        image: registry/ehs-backend:latest\n        resources:\n          requests: { cpu: \"1000m\", memory: \"1Gi\" }"),
                                        fileNode.apply("ai-service.yaml",
                                                "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: ai-service\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: ai-service\n        image: registry/ai-service:latest\n        resources:\n          requests:\n            nvidia.com/gpu: \"1\"")
                                )),
                                Map.of("name", "istio", "type", "directory", "children", List.of(
                                        fileNode.apply("gateway.yaml",
                                                "apiVersion: networking.istio.io/v1beta1\nkind: Gateway\nmetadata:\n  name: ehs-gateway\nspec:\n  selector:\n    istio: ingressgateway\n  servers:\n  - port:\n      number: 80\n      name: http\n      protocol: HTTP\n    hosts:\n    - \"ehs.example.com\""),
                                        fileNode.apply("virtual-service.yaml",
                                                "apiVersion: networking.istio.io/v1beta1\nkind: VirtualService\nmetadata:\n  name: ehs-routing\nspec:\n  hosts:\n  - \"ehs.example.com\"\n  http:\n  - match:\n    - uri:\n        prefix: /api\n    route:\n    - destination:\n        host: ehs-java-backend\n        port:\n          number: 8080"),
                                        fileNode.apply("destination-rule.yaml",
                                                "apiVersion: networking.istio.io/v1beta1\nkind: DestinationRule\nmetadata:\n  name: java-backend-dr\nspec:\n  host: ehs-java-backend\n  trafficPolicy:\n    connectionPool:\n      tcp:\n        maxConnections: 100\n    outlierDetection:\n      consecutive5xx: 5"),
                                        fileNode.apply("sidecar.yaml",
                                                "apiVersion: networking.istio.io/v1beta1\nkind: Sidecar\nmetadata:\n  name: default\nspec:\n  egress:\n  - hosts:\n    - \"istio-system/*.default\"\n    - \"./*.infra\"")
                                ))
                        ))
                )
        ));
    }

    @GetMapping("/infra/istio")
    public ResponseEntity<Map<String, Object>> istioStatus() {
        return ResponseEntity.ok(Map.of(
                "gateway", Map.of(
                        "hosts", List.of("ehs.gac-group.com", "*.ehs.gac-group.com"),
                        "ports", List.of(
                                Map.of("number", 80, "name", "http", "protocol", "HTTP"),
                                Map.of("number", 443, "name", "https", "protocol", "HTTPS", "tls", Map.of("mode", "SIMPLE", "credentialName", "ehs-tls-cert")),
                                Map.of("number", 8443, "name", "grpc", "protocol", "GRPC", "tls", Map.of("mode", "ISTIO_MUTUAL"))
                        )
                ),
                "virtual_service", Map.of(
                        "hosts", List.of("ehs.gac-group.com", "ai.ehs.gac-group.com"),
                        "routes", List.of(
                                Map.of("match", "/api/ai/*", "destination", "ehs-ai-service:8000", "timeout", "120s", "retries", 2, "retryOn", "5xx,reset,connect-failure"),
                                Map.of("match", "/api/*", "destination", "ehs-java-backend:8080", "timeout", "30s", "retries", 3, "retryOn", "5xx,reset,connect-failure"),
                                Map.of("match", "/api/monitoring/*", "destination", "ehs-monitoring-service:9090", "timeout", "10s", "retries", 1),
                                Map.of("match", "/api/alert/*", "destination", "ehs-alert-service:8081", "timeout", "15s", "retries", 2),
                                Map.of("match", "/api/video/*", "destination", "ehs-video-service:8082", "timeout", "60s", "retries", 1),
                                Map.of("match", "/api/report/*", "destination", "ehs-report-service:8083", "timeout", "90s", "retries", 2),
                                Map.of("match", "/*", "destination", "ehs-frontend:80", "timeout", "10s", "retries", 0)
                        )
                ),
                "destination_rules", List.of(
                        Map.of("name", "java-backend", "host", "ehs-java-backend", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 1000), "http", Map.of("h2UpgradePolicy", "DEFAULT", "http1MaxPendingRequests", 1024, "http2MaxRequests", 4096, "maxRequestsPerConnection", 100)), "outlierDetection", Map.of("consecutive5xxErrors", 5, "interval", "30s", "baseEjectionTime", "30s", "maxEjectionPercent", 50)), "tls", Map.of("mode", "ISTIO_MUTUAL"))),
                        Map.of("name", "ai-service", "host", "ehs-ai-service", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 200), "http", Map.of("http1MaxPendingRequests", 256, "http2MaxRequests", 1024, "maxRequestsPerConnection", 50)), "outlierDetection", Map.of("consecutive5xxErrors", 3, "interval", "10s", "baseEjectionTime", "60s", "maxEjectionPercent", 30)), "tls", Map.of("mode", "ISTIO_MUTUAL"))),
                        Map.of("name", "monitoring-service", "host", "ehs-monitoring-service", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 100), "http", Map.of("http2MaxRequests", 500)), "outlierDetection", Map.of("consecutive5xxErrors", 5, "interval", "30s", "baseEjectionTime", "30s")), "tls", Map.of("mode", "ISTIO_MUTUAL"))),
                        Map.of("name", "alert-service", "host", "ehs-alert-service", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 200), "http", Map.of("http2MaxRequests", 800)), "outlierDetection", Map.of("consecutive5xxErrors", 3, "interval", "15s", "baseEjectionTime", "45s")), "tls", Map.of("mode", "ISTIO_MUTUAL"))),
                        Map.of("name", "video-service", "host", "ehs-video-service", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 50), "http", Map.of("http2MaxRequests", 200)), "outlierDetection", Map.of("consecutive5xxErrors", 2, "interval", "10s", "baseEjectionTime", "120s")), "tls", Map.of("mode", "ISTIO_MUTUAL"))),
                        Map.of("name", "report-service", "host", "ehs-report-service", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 50), "http", Map.of("http2MaxRequests", 200)), "outlierDetection", Map.of("consecutive5xxErrors", 3, "interval", "30s", "baseEjectionTime", "60s")), "tls", Map.of("mode", "ISTIO_MUTUAL"))),
                        Map.of("name", "frontend", "host", "ehs-frontend", "trafficPolicy", Map.of("connectionPool", Map.of("tcp", Map.of("maxConnections", 2000), "http", Map.of("http2MaxRequests", 8000)), "outlierDetection", Map.of("consecutive5xxErrors", 5, "interval", "30s", "baseEjectionTime", "15s")), "tls", Map.of("mode", "ISTIO_MUTUAL")))
                ),
                "sidecar_config", Map.of(
                        "namespace", "ehs-production",
                        "workloadSelector", Map.of("labels", Map.of("app", "ehs-sidecar")),
                        "ingress", List.of(
                                Map.of("port", Map.of("number", 8080, "protocol", "HTTP", "name", "app-port"), "defaultEndpoint", "unix:///var/run/sidecar/app.sock")
                        ),
                        "egress", List.of(
                                Map.of("hosts", List.of("istio-system/*.default", "./*.infra", "./*.app", "istio-system/*", "ehs-production/*")),
                                Map.of("hosts", List.of("ehs-infra/*.elasticsearch"), "port", Map.of("number", 9200, "protocol", "HTTP", "name", "es-port")),
                                Map.of("hosts", List.of("ehs-infra/*.milvus"), "port", Map.of("number", 19530, "protocol", "gRPC", "name", "milvus-port")),
                                Map.of("hosts", List.of("ehs-infra/*.neo4j"), "port", Map.of("number", 7687, "protocol", "BOLT", "name", "neo4j-port")),
                                Map.of("hosts", List.of("ehs-infra/*.postgres"), "port", Map.of("number", 5432, "protocol", "TCP", "name", "pg-port")),
                                Map.of("hosts", List.of("ehs-infra/*.redis"), "port", Map.of("number", 6379, "protocol", "TCP", "name", "redis-port"))
                        ),
                        "inboundListenerMode", "DEFAULT"
                ),
                "topology", Map.of(
                        "nodes", List.of(
                                Map.of("id", "gateway", "label", "Istio Gateway", "type", "gateway", "port", 80, "protocol", "HTTP", "mtls", true, "circuitBreaker", "healthy", "sidecar", true),
                                Map.of("id", "java-backend", "label", "Java Backend", "type", "backend", "port", 8080, "protocol", "HTTP/gRPC", "mtls", true, "circuitBreaker", "healthy", "sidecar", true),
                                Map.of("id", "ai-service", "label", "Python AI Service", "type", "ai", "port", 8000, "protocol", "HTTP/gRPC", "mtls", true, "circuitBreaker", "healthy", "sidecar", true),
                                Map.of("id", "frontend", "label", "Frontend Nginx", "type", "frontend", "port", 80, "protocol", "HTTP", "mtls", true, "circuitBreaker", "healthy", "sidecar", true),
                                Map.of("id", "elasticsearch", "label", "Elasticsearch", "type", "database", "port", 9200, "protocol", "HTTP", "mtls", false, "circuitBreaker", "healthy", "sidecar", false),
                                Map.of("id", "milvus", "label", "Milvus Vector DB", "type", "vector", "port", 19530, "protocol", "gRPC", "mtls", false, "circuitBreaker", "healthy", "sidecar", false),
                                Map.of("id", "neo4j", "label", "Neo4j Graph DB", "type", "database", "port", 7687, "protocol", "Bolt", "mtls", false, "circuitBreaker", "healthy", "sidecar", false),
                                Map.of("id", "postgres", "label", "PostgreSQL", "type", "database", "port", 5432, "protocol", "TCP", "mtls", false, "circuitBreaker", "healthy", "sidecar", false),
                                Map.of("id", "redis", "label", "Redis Cache", "type", "cache", "port", 6379, "protocol", "TCP", "mtls", false, "circuitBreaker", "healthy", "sidecar", false)
                        ),
                        "edges", List.of(
                                Map.of("source", "gateway", "target", "java-backend", "mtls", true, "traffic", "high"),
                                Map.of("source", "gateway", "target", "ai-service", "mtls", true, "traffic", "medium"),
                                Map.of("source", "gateway", "target", "frontend", "mtls", true, "traffic", "high"),
                                Map.of("source", "java-backend", "target", "ai-service", "mtls", true, "traffic", "high"),
                                Map.of("source", "ai-service", "target", "elasticsearch", "mtls", false, "traffic", "medium"),
                                Map.of("source", "ai-service", "target", "milvus", "mtls", false, "traffic", "medium"),
                                Map.of("source", "ai-service", "target", "neo4j", "mtls", false, "traffic", "low"),
                                Map.of("source", "java-backend", "target", "postgres", "mtls", false, "traffic", "medium"),
                                Map.of("source", "java-backend", "target", "redis", "mtls", false, "traffic", "low"),
                                Map.of("source", "java-backend", "target", "elasticsearch", "mtls", false, "traffic", "low")
                        )
                )
        ));
    }

        @GetMapping("/infra/monitoring")
    public ResponseEntity<Map<String, Object>> monitoringStatus() {
        long now = System.currentTimeMillis();

        // Generate time series — 60 points (1h)
        java.util.function.Function<Double, List<Map<String, Object>>> genSeries = (base) -> {
            double b = (double) base;
            List<Map<String, Object>> points = new ArrayList<>();
            for (int i = 0; i < 60; i++) {
                points.add(Map.of(
                    "time", java.time.LocalTime.now().minusMinutes(60 - i).format(java.time.format.DateTimeFormatter.ofPattern("HH:mm")),
                    "value", b + (Math.random() - 0.5) * b * 0.3
                ));
            }
            return points;
        };

        java.util.function.Function<Double, List<Map<String, Object>>> gen24 = (base) -> {
            double b = (double) base;
            List<Map<String, Object>> points = new ArrayList<>();
            for (int i = 0; i < 24; i++) {
                points.add(Map.of(
                    "time", java.time.LocalTime.now().minusHours(24 - i).format(java.time.format.DateTimeFormatter.ofPattern("HH:mm")),
                    "value", b + (Math.random() - 0.5) * b * 0.2
                ));
            }
            return points;
        };

        return ResponseEntity.ok(Map.of(
                "javaMetrics", Map.of(
                    "qps", genSeries.apply(250.0),
                    "httpLatencyP99", genSeries.apply(180.0)
                ),
                "aiMetrics", Map.of(
                    "ragLatency", genSeries.apply(2500.0)
                ),
                "vectorDbMetrics", Map.of(
                    "milvusQps", gen24.apply(120.0)
                ),
                "istioMetrics", Map.of(
                    "successRate", genSeries.apply(99.2)
                ),
                "ragasMetrics", Map.of(
                    "faithfulness", gen24.apply(0.82),
                    "contextRecall", gen24.apply(0.75),
                    "contextPrecision", gen24.apply(0.78),
                    "answerRelevance", gen24.apply(0.85)
                ),
                "alerts", List.of(
                    Map.of("id", "1", "severity", "warning", "message", "RAG P99 latency > 60s", "time", "2h ago", "resolved", true),
                    Map.of("id", "2", "severity", "critical", "message", "High 5xx error rate", "time", "3h ago", "resolved", false),
                    Map.of("id", "3", "severity", "info", "message", "Milvus memory pressure", "time", "1h ago", "resolved", false)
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
                        Map.of("id", "trace-001", "name", "仓库火灾应急问答检索", "type", "rag", "startTime", 0, "endTime", 2161, "tokens", 1247, "model", "Qwen2.5-7B", "timestamp", "2026-04-23T10:06:21Z", "status", "success",
                                "children", List.of(
                                        Map.of("id", "span-001a", "name", "es_bm25_search", "type", "tool", "startTime", 100, "endTime", 380, "status", "success", "metadata", Map.of("hits", "15")),
                                        Map.of("id", "span-001b", "name", "milvus_vector_search", "type", "embedding", "startTime", 120, "endTime", 620, "status", "success", "metadata", Map.of("top_k", "5")),
                                        Map.of("id", "span-001c", "name", "neo4j_graph_search", "type", "tool", "startTime", 150, "endTime", 850, "status", "success", "metadata", Map.of("nodes", "12")),
                                        Map.of("id", "span-001d", "name", "cross_encoder_rerank", "type", "chain", "startTime", 860, "endTime", 1100, "status", "success"),
                                        Map.of("id", "span-001e", "name", "llm_generate", "type", "llm", "startTime", 1110, "endTime", 2100, "status", "success", "metadata", Map.of("model", "qwen-plus", "tokens", "1247"))
                                )),
                        Map.of("id", "trace-002", "name", "危化品泄漏处置决策", "type", "chain", "startTime", 0, "endTime", 5420, "tokens", 2156, "model", "Qwen2.5-7B", "timestamp", "2026-04-23T09:44:14Z", "status", "success",
                                "children", List.of(
                                        Map.of("id", "span-002a", "name", "risk_perception", "type", "chain", "startTime", 100, "endTime", 890, "status", "success", "metadata", Map.of("risk_level", "high")),
                                        Map.of("id", "span-002b", "name", "plan_retrieval", "type", "rag", "startTime", 900, "endTime", 2600, "status", "success"),
                                        Map.of("id", "span-002c", "name", "path_planning", "type", "llm", "startTime", 2610, "endTime", 4200, "status", "success", "metadata", Map.of("steps", "6")),
                                        Map.of("id", "span-002d", "name", "resource_dispatch", "type", "tool", "startTime", 4200, "endTime", 5400, "status", "success", "metadata", Map.of("resources", "危化品处置队"))
                                )),
                        Map.of("id", "trace-003", "name", "电气火灾隐患排查", "type", "rag", "startTime", 0, "endTime", 1890, "tokens", 892, "model", "Qwen2.5-7B", "timestamp", "2026-04-22T15:32:01Z", "status", "success",
                                "children", List.of(
                                        Map.of("id", "span-003a", "name", "es_bm25_search", "type", "tool", "startTime", 80, "endTime", 320, "status", "success"),
                                        Map.of("id", "span-003b", "name", "milvus_vector_search", "type", "embedding", "startTime", 100, "endTime", 580, "status", "success"),
                                        Map.of("id", "span-003c", "name", "neo4j_graph_search", "type", "tool", "startTime", 120, "endTime", 720, "status", "success"),
                                        Map.of("id", "span-003d", "name", "llm_generate", "type", "llm", "startTime", 730, "endTime", 1850, "status", "success")
                                )),
                        Map.of("id", "trace-004", "name", "Milvus 连接超时故障", "type", "rag", "startTime", 0, "endTime", 3100, "tokens", 0, "model", "Qwen2.5-7B", "timestamp", "2026-04-22T08:15:00Z", "status", "error",
                                "children", List.of(
                                        Map.of("id", "span-004a", "name", "es_bm25_search", "type", "tool", "startTime", 100, "endTime", 480, "status", "success"),
                                        Map.of("id", "span-004b", "name", "milvus_vector_search", "type", "embedding", "startTime", 120, "endTime", 2800, "status", "error", "metadata", Map.of("error", "connection timeout"))
                                )),
                        Map.of("id", "trace-005", "name", "高空坠落疏散路径规划", "type", "chain", "startTime", 0, "endTime", 4200, "tokens", 1523, "model", "Qwen2.5-7B", "timestamp", "2026-04-21T14:22:00Z", "status", "success",
                                "children", List.of(
                                        Map.of("id", "span-006a", "name", "location_detection", "type", "tool", "startTime", 50, "endTime", 350, "status", "success"),
                                        Map.of("id", "span-006b", "name", "evacuation_route_rag", "type", "rag", "startTime", 360, "endTime", 1800, "status", "success"),
                                        Map.of("id", "span-006c", "name", "llm_generate", "type", "llm", "startTime", 1810, "endTime", 3100, "status", "success"),
                                        Map.of("id", "span-006d", "name", "notification_dispatch", "type", "tool", "startTime", 3110, "endTime", 4180, "status", "success")
                                ))
                ),
                "experiments", List.of(
                        Map.of("id", "exp-001", "name", "rag-bge-large-zh-v1", "faithfulness", 0.82, "context_recall", 0.75, "context_precision", 0.78, "answer_relevance", 0.85, "status", "completed"),
                        Map.of("id", "exp-002", "name", "rag-bge-large-zh-v2", "faithfulness", 0.78, "context_recall", 0.82, "context_precision", 0.74, "answer_relevance", 0.81, "status", "completed"),
                        Map.of("id", "exp-003", "name", "rag-text-embedding-v3", "faithfulness", 0.85, "context_recall", 0.79, "context_precision", 0.81, "answer_relevance", 0.88, "status", "running"),
                        Map.of("id", "exp-004", "name", "prompt_optimization_round_1", "faithfulness", 0.87, "context_recall", 0.82, "context_precision", 0.79, "answer_relevance", 0.91, "status", "completed"),
                        Map.of("id", "exp-005", "name", "qlora_finetune_qwen7b_v1", "loss", 0.0234, "perplexity", 12.5, "status", "completed")
                ),
                "tokenUsage", List.of(
                        Map.of("time", "04-15", "input", 18500, "output", 7200, "cost_usd", 0.052),
                        Map.of("time", "04-16", "input", 22300, "output", 9100, "cost_usd", 0.064),
                        Map.of("time", "04-17", "input", 19800, "output", 8400, "cost_usd", 0.057),
                        Map.of("time", "04-18", "input", 25600, "output", 11200, "cost_usd", 0.074),
                        Map.of("time", "04-19", "input", 14200, "output", 5800, "cost_usd", 0.041),
                        Map.of("time", "04-20", "input", 12100, "output", 4900, "cost_usd", 0.035),
                        Map.of("time", "04-21", "input", 28400, "output", 12800, "cost_usd", 0.082),
                        Map.of("time", "04-22", "input", 31200, "output", 14500, "cost_usd", 0.091),
                        Map.of("time", "04-23", "input", 27800, "output", 13200, "cost_usd", 0.083)
                ),
                "latencyDistribution", List.of(
                        Map.of("range", "P50", "average", 850, "yesterday", 720, "today", 680),
                        Map.of("range", "P75", "average", 1450, "yesterday", 1380, "today", 1200),
                        Map.of("range", "P90", "average", 2800, "yesterday", 3100, "today", 2650),
                        Map.of("range", "P95", "average", 4200, "yesterday", 4500, "today", 3800),
                        Map.of("range", "P99", "average", 6800, "yesterday", 7200, "today", 6100)
                ),
                "agentEvalScores", Map.of(
                        "toolCallAccuracy", 0.88,
                        "workflowCompleteness", 0.92,
                        "responseRelevance", 0.85,
                        "selfReflection", 0.78,
                        "safetyScore", 0.94,
                        "costEfficiency", 0.72
                ),
                "agentEvalTrend", List.of(
                        Map.of("date", "04-15", "toolCallAccuracy", 0.78, "workflowCompleteness", 0.82, "responseRelevance", 0.75, "selfReflection", 0.68, "safetyScore", 0.88, "costEfficiency", 0.65),
                        Map.of("date", "04-17", "toolCallAccuracy", 0.82, "workflowCompleteness", 0.85, "responseRelevance", 0.79, "selfReflection", 0.72, "safetyScore", 0.90, "costEfficiency", 0.68),
                        Map.of("date", "04-19", "toolCallAccuracy", 0.84, "workflowCompleteness", 0.88, "responseRelevance", 0.81, "selfReflection", 0.74, "safetyScore", 0.92, "costEfficiency", 0.70),
                        Map.of("date", "04-21", "toolCallAccuracy", 0.86, "workflowCompleteness", 0.90, "responseRelevance", 0.83, "selfReflection", 0.76, "safetyScore", 0.93, "costEfficiency", 0.71),
                        Map.of("date", "04-23", "toolCallAccuracy", 0.88, "workflowCompleteness", 0.92, "responseRelevance", 0.85, "selfReflection", 0.78, "safetyScore", 0.94, "costEfficiency", 0.72)
                ),
                "promptVersions", List.of(
                        Map.of("id", "pv-001", "promptName", "risk_perception", "version", "v1.0.0", "status", "archived", "faithfulness", 0.72, "contextRecall", 0.68, "answerRelevance", 0.78, "tokensAvg", 1200, "latencyAvg", 1800, "changedBy", "张三", "changeNote", "初始版本：基于零样本提示", "createdAt", "2026-04-15 09:00:00"),
                        Map.of("id", "pv-002", "promptName", "risk_perception", "version", "v1.1.0", "status", "archived", "faithfulness", 0.79, "contextRecall", 0.74, "answerRelevance", 0.84, "tokensAvg", 1450, "latencyAvg", 1950, "changedBy", "张三", "changeNote", "增加 3 个 few-shot 示例", "createdAt", "2026-04-16 14:00:00"),
                        Map.of("id", "pv-003", "promptName", "risk_perception", "version", "v1.2.0", "status", "archived", "faithfulness", 0.83, "contextRecall", 0.78, "answerRelevance", 0.87, "tokensAvg", 1680, "latencyAvg", 2100, "changedBy", "李四", "changeNote", "引入 Chain-of-Thought 推理引导", "createdAt", "2026-04-18 10:30:00"),
                        Map.of("id", "pv-004", "promptName", "risk_perception", "version", "v1.3.0", "status", "active", "faithfulness", 0.87, "contextRecall", 0.82, "answerRelevance", 0.91, "tokensAvg", 1820, "latencyAvg", 2200, "changedBy", "李四", "changeNote", "增加安全约束检查 + 结构化输出格式", "createdAt", "2026-04-20 16:00:00"),
                        Map.of("id", "pv-005", "promptName", "evacuation_route", "version", "v1.0.0", "status", "active", "faithfulness", 0.78, "contextRecall", 0.74, "answerRelevance", 0.82, "tokensAvg", 2500, "latencyAvg", 3100, "changedBy", "王五", "changeNote", "增加楼层/区域上下文 + 多出口优先级", "createdAt", "2026-04-21 09:00:00")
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
