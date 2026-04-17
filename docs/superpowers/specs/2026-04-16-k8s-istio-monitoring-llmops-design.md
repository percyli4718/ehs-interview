# Design: EHS 智能安保决策中台 - K8s + Istio + 监控 + LLMOps 完善方案

> 2026-04-16 | 基于方案 A（K3s 轻量本地部署）

---

## 1. 目标

完善 EHS 项目代码，使简历上写的 Istio、Kubernetes、可视化监控、LLMOps、MLOps 等技术点有对应代码佐证，避免面试时"简历有但代码无"的风险。

---

## 2. 现状分析

### 2.1 已有内容（无需补充）

| 能力 | 代码位置 |
|------|---------|
| Java 21 + Spring Cloud Gateway | `backend/` |
| Python FastAPI + LangGraph Multi-Agent | `python/ai_service/` |
| GraphRAG 三路召回 (ES+Milvus+Neo4j) | `python/ai_service/rag/` |
| Ragas LLMOps 评估框架 | `python/ai_service/evals/` |
| Docker Compose 部署 | `docker-compose.yml` |
| React + Vite 前端 | `frontend/` |
| gRPC 异构通信 | `backend/src/` |
| COLA+DDD 架构 | `docs/architecture/` |

### 2.2 缺失内容（需补充）

| 优先级 | 缺失项 | 简历位置 | 风险 |
|--------|--------|---------|------|
| P0 | Istio Service Mesh | 简历核心技能 | 高 |
| P0 | Kubernetes 部署配置 | 云原生架构 | 高 |
| P1 | Prometheus + Grafana 监控 | 可观测性 | 中 |
| P1 | LangFuse 可观测性 | LLMOps | 中 |
| P1 | MLflow LLM 实验管理 | MLOps | 中 |
| P2 | AgentEvals Agent 评估 | LLMOps | 低 |
| P2 | CI/CD 流水线 | 工程化 | 低 |

---

## 3. 架构设计

### 3.1 整体架构

```
用户请求
    │
    ▼
Istio Gateway + Ingress (替代 Nginx)
    │
    ▼ VirtualService 路由
┌──────────────────┬──────────────────┬──────────────────┐
│  Java Backend     │  Python AI       │  Frontend         │
│  (Sidecar Envoy) │  (Sidecar Envoy) │  (Sidecar Envoy)  │
│  2 replicas      │  1 replica       │  1 replica        │
└────────┬─────────┴────────┬─────────┴─────────┬─────────┘
         │ mTLS 安全通信    │                   │
         ▼                  ▼                   ▼
    ┌─────────────────────────────────────────────────┐
    │         基础设施层 (无 Sidecar)                    │
    │  ES / Milvus / Neo4j / PostgreSQL / Redis         │
    └─────────────────────────────────────────────────┘

Prometheus 采集指标 → Grafana 展示
LangFuse 追踪全链路延迟
MLflow 管理 LLM 实验
```

### 3.2 资源规划

| 服务 | CPU (req/max) | 内存 (req/max) | 副本 |
|------|--------------|---------------|------|
| java-backend | 1000m/2000m | 1Gi/2Gi | 2 |
| ai-service | 500m/1500m | 2Gi/4Gi | 1 |
| frontend | 50m/200m | 64Mi/128Mi | 1 |
| postgres | 200m/500m | 512Mi/1Gi | 1 |
| milvus | 500m/1000m | 2Gi/4Gi | 1 |
| **总计** | **~3.5 cores** | **~6-8 GB** | **7 副本** |

---

## 4. 目录结构

```
infra/k8s/
├── base/                          # Kustomize base
│   ├── kustomization.yaml
│   ├── namespaces.yaml
│   ├── configmap.yaml
│   ├── secrets.yaml
│   └── pvc.yaml
├── services/
│   ├── postgres-statefulset.yaml
│   ├── redis-deployment.yaml
│   ├── es-statefulset.yaml
│   ├── milvus-deployment.yaml
│   ├── neo4j-deployment.yaml
│   ├── java-backend-deployment.yaml
│   ├── ai-service-deployment.yaml
│   └── frontend-deployment.yaml
├── istio/
│   ├── gateway.yaml
│   ├── virtual-service.yaml
│   ├── destination-rule.yaml
│   └── sidecar.yaml
└── monitoring/
    ├── prometheus.yaml
    ├── grafana-deployment.yaml
    ├── service-monitors.yaml
    ├── langfuse-deployment.yaml
    ├── mlflow-deployment.yaml
    └── dashboards/

python/ai_service/evals/
├── ragas_evaluator.py             # 已有，完善
└── agent_evaluator.py             # 新增，AgentEvals 封装
```

---

## 5. 各组件详细设计

### 5.1 Kubernetes 部署

- **Kustomize** 分层管理：base（通用配置）+ istio（网络配置）+ monitoring（可观测性）
- **StatefulSet** 用于有状态服务（PostgreSQL/ES/Milvus/Neo4j）
- **Deployment** 用于无状态服务（Java/Python/Frontend）
- **PVC** 持久化存储数据库数据
- **HPA** 水平自动扩（Java Backend 2-5 副本，基于 CPU 利用率 > 70%）

### 5.2 Istio Service Mesh

**Gateway**：替代 Nginx 作为入口网关，配置 hosts: `ehs.local`

**VirtualService**：
- `/api` → Java Backend :8080
- `/api/ai` → Python AI :8000
- `/` → Frontend :80

**DestinationRule**：
- Java Backend：连接池限制 100，outlierDetection（5xx 错误 5 次后隔离 30 秒）
- AI Service：连接池限制 50，超时 60 秒

**解决现有问题**：Java→Python 首次调用超时 5 分钟，通过 Istio outlierDetection 自动熔断重试，压缩到 30 秒

**Sidecar**：限制监听范围，仅监听 `./java-backend`, `./ai-service`, `./*`，避免监听基础设施服务

### 5.3 Prometheus + Grafana 监控

**Prometheus 采集源**：
- Java Backend → `/actuator/prometheus`（Spring Boot Actuator）
- Python AI → `/metrics`（FastAPI 自定义 metrics）
- Istio Sidecar → 自动采集（istio.io metrics）
- 基础设施 → 自定义 exporters

**Grafana 6 个仪表盘**：
1. 服务健康总览（Pod 状态/CPU/内存/QPS）
2. Java Backend 指标（JVM 堆/GC/HTTP 延迟/gRPC 成功率）
3. AI 服务指标（RAG 延迟/Agent 耗时/召回命中率）
4. 向量数据库监控（Milvus QPS/ES 索引/Neo4j 耗时）
5. Istio 流量分析（成功率/5xx 错误/熔断/mTLS）
6. LLMOps 质量面板（Ragas 评分/忠实度/幻觉告警）

**AlertManager 告警规则**：
- Java Pod 重启 > 3次/5分钟 → OOM 疑似
- RAG 检索 P99 延迟 > 60s → 性能瓶颈
- Istio 5xx 错误率 > 5% → 通信异常
- AI 服务忠实度评分 < 0.7 → LLM 幻觉告警

### 5.4 LangFuse 可观测性

- 从 docker-compose.yml 注释状态改为完整启用
- K8s Deployment 连接 PostgreSQL
- Python AI 服务集成 LangFuse SDK（`langfuse` pip 包）
- 追踪：每个 Agent 步骤、每次 GraphRAG 检索、每次 LLM 调用
- 仪表盘：延迟分布、Token 消耗、用户反馈、Trace 链路

### 5.5 MLflow LLM 实验管理

- K8s Deployment 作为独立服务运行
- 记录：不同 Prompt 版本的 RAG 效果对比、不同 embedding 模型的检索质量
- 模型注册：记录每次实验的 metrics（Faithfulness/Recall/Precision）
- 可视化：localhost:5000 查看实验对比

### 5.6 RAG 评估体系

| 组件 | 职责 | 使用场景 |
|------|------|---------|
| **Ragas** | CI 快速判断 | Faithfulness/Recall/Precision，阈值检查 |
| **MLflow Evaluate** | 实验管理 | 记录每次评估结果，对比不同配置效果 |

**面试话术**："Ragas 做自动化 RAG 评估，MLflow 做实验管理和模型版本追踪，两者互补。CI 门禁用 Ragas 快速判断，长期趋势用 MLflow 追踪。"

### 5.7 Agent 评估（AgentEvals）

- 封装 LangChain AgentEvals 为 Python 模块
- 评估维度：工具调用正确性、步骤完整性、自反思效果
- 四级 Agent 评估：风险感知准确率、预案检索命中率、路径规划合理度、资源调度覆盖率

---

## 6. CI 质量门禁

```yaml
部署前自动评估：
1. Ragas 评估 RAG 检索质量
   - Faithfulness ≥ 0.7  (防幻觉)
   - Context Recall ≥ 0.6 (检索完整性)

2. AgentEvals 评估 Agent 决策质量
   - Tool Call Accuracy ≥ 0.8
   - Workflow Completeness ≥ 0.9

3. 如果任一指标不达标 → 阻断部署，记录到 MLflow
```

---

## 7. 部署流程

```bash
# 1. 安装 K3s（轻量 K8s，2GB 内存）
curl -sfL https://get.k3s.io | sh -

# 2. 安装 Istio
istioctl install --set profile=minimal -y

# 3. 部署基础设施
kubectl apply -k infra/k8s/base/

# 4. 部署 Istio 配置
kubectl apply -k infra/k8s/istio/

# 5. 部署监控
kubectl apply -k infra/k8s/monitoring/

# 6. 验证
kubectl get pods -n ehs-system
istioctl analyze
```

---

## 8. 面试演示路径

| 演示内容 | URL/命令 |
|---------|---------|
| 前端页面 | `http://ehs.local` |
| Grafana 监控 | `http://localhost:3000` |
| LangFuse 追踪 | `http://localhost:3001` |
| MLflow 实验 | `http://localhost:5000` |
| Kiali 拓扑 | `istioctl dashboard kiali` |
| Pod 状态 | `kubectl get pods -n ehs-system` |
| Sidecar 注入 | `kubectl get pods -o jsonpath='{.spec.containers[*].name}'` |
| Istio 分析 | `istioctl analyze -n ehs-system` |
