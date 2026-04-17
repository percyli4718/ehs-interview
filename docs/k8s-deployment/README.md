# EHS K8s 面试演示部署指南

## 架构总览

本项目采用 Kustomize 分层部署架构，按环境逐步叠加配置：

```
                    ┌──────────────────────────────────────────┐
                    │            Monitoring Layer               │
                    │  Prometheus + Grafana + LangFuse + MLflow │
                    ├──────────────────────────────────────────┤
                    │            Istio Mesh Layer               │
                    │  Gateway + VirtualService + Sidecar       │
                    ├──────────────────────────────────────────┤
                    │            Services Layer                 │
                    │  Frontend + Java + AI + ES + Milvus + ... │
                    ├──────────────────────────────────────────┤
                    │            Base Layer                     │
                    │  Namespace + ConfigMap + Secrets + PVC    │
                    └──────────────────────────────────────────┘
```

### 分层说明

| 层级 | 目录 | 内容 |
|------|------|------|
| **Base** | `infra/k8s/base/` | 命名空间、ConfigMap、Secrets、PVC |
| **Services** | `infra/k8s/services/` | 8 个核心服务：PostgreSQL, Redis, ES, Milvus, Neo4j, AI, Java, Frontend |
| **Istio** | `infra/k8s/istio/` | Gateway, VirtualService, DestinationRule, Sidecar 配置 |
| **Monitoring** | `infra/k8s/monitoring/` | Prometheus, Grafana, AlertRules, ServiceMonitors, LangFuse, MLflow |

## 前置条件

| 组件 | 版本 | 安装方式 |
|------|------|---------|
| K3s | >= 1.28 | `curl -sfL https://get.k3s.io | sh -` |
| kubectl | >= 1.28 | `snap install kubectl --classic` |
| Istio | >= 1.20 | `istioctl install --set profile=demo -y` |
| Kustomize | >= 5.0 | `snap install kustomize` |

### 验证环境

```bash
# 确认 K3s 正常运行
kubectl cluster-info

# 确认 Istio 已安装
istioctl verify-install

# 确认 kustomize 可用
kustomize version
```

## 部署步骤

按层级顺序依次部署，每层确认就绪后再进入下一层。

### Step 1: Base 基础设施

```bash
kubectl apply -k infra/k8s/base/

# 验证
kubectl get namespace ehs-system
kubectl get configmap -n ehs-system
kubectl get pvc -n ehs-system
```

### Step 2: 核心服务

```bash
kubectl apply -k infra/k8s/services/

# 验证（等待所有 Pod 运行中）
kubectl get pods -n ehs-system -w

# 确认就绪
kubectl wait --for=condition=Ready pod --all -n ehs-system --timeout=300s
```

包含以下服务：

| 服务 | 类型 | 端口 | 说明 |
|------|------|------|------|
| postgres | StatefulSet | 5432 | 业务数据库 |
| redis | Deployment | 6379 | 缓存与会话 |
| elasticsearch | StatefulSet | 9200 | BM25 关键词检索 |
| milvus | Deployment | 19530 | 向量检索 |
| neo4j | Deployment | 7687 | 图谱检索 |
| ai-service | Deployment | 8000/50051 | Python AI 服务 (REST/gRPC) |
| java-backend | Deployment | 8080 | Java 后端网关 |
| frontend | Deployment | 80 | React 18 前端 (Nginx) |

### Step 3: Istio 服务网格

```bash
kubectl apply -k infra/k8s/istio/

# 验证
kubectl get gateway -n ehs-system
kubectl get virtualservice -n ehs-system
kubectl get destinationrule -n ehs-system
```

路由规则：

```
外部请求 → Istio IngressGateway
    ├── /api/ai/*     → ehs-ai-service:8000  (Python AI, timeout 300s)
    ├── /api/*        → ehs-java-backend:8080 (Java 后端, timeout 60s)
    └── /*            → ehs-frontend:80       (前端, catch-all)
```

### Step 4: 监控与可观测性

```bash
kubectl apply -k infra/k8s/monitoring/

# 验证
kubectl get pods -n ehs-system | grep -E 'grafana|prometheus|langfuse|mlflow'
```

包含以下服务：

| 服务 | 端口 | 说明 |
|------|------|------|
| prometheus | 9090 | 指标采集 |
| grafana | 3000 | 可视化仪表板 |
| langfuse | 3001 | LLM Trace 追踪 |
| mlflow | 5000 | 实验追踪 + 模型注册 |

## 服务访问

### 本地开发 (NodePort / Port-Forward)

```bash
# 前端
kubectl port-forward svc/ehs-frontend -n ehs-system 8080:80
# 访问: http://localhost:8080

# API (Java 后端)
kubectl port-forward svc/ehs-java-backend -n ehs-system 8080:8080
# 访问: http://localhost:8080/api

# Grafana
kubectl port-forward svc/ehs-grafana -n ehs-system 3000:3000
# 访问: http://localhost:3000
# 账号: admin / ehs123456

# LangFuse
kubectl port-forward svc/ehs-langfuse -n ehs-system 3001:3000
# 访问: http://localhost:3001

# MLflow
kubectl port-forward svc/ehs-mlflow -n ehs-system 5000:5000
# 访问: http://localhost:5000

# Kiali (Istio 可视化)
kubectl port-forward svc/kiali -n istio-system 20001:20001
# 访问: http://localhost:20001
```

### 服务 URL 汇总

| 服务 | URL | 认证 |
|------|-----|------|
| 前端 | `http://<cluster-ip>:80/` | 无 |
| API | `http://<cluster-ip>:80/api` | 无 |
| Grafana | `http://<cluster-ip>:3000` | admin / ehs123456 |
| Prometheus | `http://<cluster-ip>:9090` | 无 |
| LangFuse | `http://<cluster-ip>:3001` | 无 |
| MLflow | `http://<cluster-ip>:5000` | 无 |
| Kiali | `http://<cluster-ip>:20001` | 无 |

## Grafana 监控面板

Grafana 预配置 6 个核心监控面板：

### 1. 服务概览 (Service Overview)
- 所有服务 Pod 状态（Running/Pending/CrashLoopBackOff）
- CPU/内存使用率汇总
- 服务 Uptime

### 2. API 请求延迟 (API Request Latency)
- P50/P95/P99 延迟曲线
- 按端点 (/api/ai, /api/rag, etc.) 分类
- 延迟阈值告警线（P95 > 2s 警告）

### 3. 请求吞吐率 (Request Throughput)
- QPS 曲线（每秒请求数）
- 按 HTTP 状态码分类（2xx/4xx/5xx）
- 5xx 错误率告警（> 1% 触发）

### 4. RAG 检索性能 (RAG Retrieval Performance)
- ES/Milvus/Neo4j 各检索源延迟
- RRF 融合耗时
- BGE Reranker 推理延迟
- 检索命中率

### 5. LLM 调用追踪 (LLM Trace)
- Token 使用量（Input/Output）
- 调用次数/分钟
- Token 成本估算
- LangFuse 深度链接

### 6. 资源利用率 (Resource Utilization)
- 各服务 CPU/内存使用趋势
- PVC 存储使用率
- 水平扩缩容建议

## 快速验证脚本

```bash
#!/bin/bash
# quick-verify.sh — 一键验证部署状态

echo "=== Namespace ==="
kubectl get ns ehs-system

echo "=== Pods ==="
kubectl get pods -n ehs-system

echo "=== Services ==="
kubectl get svc -n ehs-system

echo "=== Istio Gateway ==="
kubectl get gateway -n ehs-system

echo "=== Virtual Services ==="
kubectl get virtualservice -n ehs-system

echo "=== Ready Check ==="
kubectl wait --for=condition=Ready pod --all -n ehs-system --timeout=60s

echo "=== Smoke Test: Frontend ==="
FRONTEND_IP=$(kubectl get svc ehs-frontend -n ehs-system -o jsonpath='{.spec.clusterIP}')
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://${FRONTEND_IP}:80/

echo "=== Smoke Test: API ==="
API_IP=$(kubectl get svc ehs-java-backend -n ehs-system -o jsonpath='{.spec.clusterIP}')
curl -s -o /dev/null -w "HTTP %{http_code}\n" http://${API_IP}:8080/api/health
```

## 故障排查

### Pod 无法启动

```bash
# 查看 Pod 事件
kubectl describe pod <pod-name> -n ehs-system

# 查看日志
kubectl logs <pod-name> -n ehs-system

# 查看上一次退出状态
kubectl logs <pod-name> -n ehs-system --previous
```

| 问题 | 原因 | 解决 |
|------|------|------|
| `ImagePullBackOff` | 镜像不存在或拉取失败 | 检查镜像名称和 tag |
| `CrashLoopBackOff` | 应用启动报错 | `kubectl logs` 查看详细错误 |
| `Pending` | 资源不足 | 检查 Node 资源 `kubectl describe node` |
| `Init:0/1` | 初始化容器未就绪 | 检查 init container 日志 |

### 服务间通信失败

```bash
# 测试 DNS 解析
kubectl run -it --rm dns-test --image=busybox --restart=Never -- nslookup ehs-postgres.ehs-system.svc.cluster.local

# 测试网络连通
kubectl run -it --rm net-test --image=nicolaka/netshoot --restart=Never -- curl -v http://ehs-ai-service:8000/health
```

### Istio 路由问题

```bash
# 查看 Envoy 代理配置
istioctl proxy-config listeners deploy/ehs-frontend.ehs-system

# 查看路由匹配
istioctl proxy-config routes deploy/istio-ingressgateway.istio-system

# 分析 VirtualService 配置
istioctl analyze -n ehs-system
```

### Grafana 无数据

```bash
# 确认 Prometheus 正常运行
kubectl get pods -n ehs-system | grep prometheus

# 检查 ServiceMonitor 是否生效
kubectl get servicemonitor -n ehs-system

# 验证 Prometheus 数据源
kubectl port-forward svc/ehs-prometheus -n ehs-system 9090:9090
# 访问 http://localhost:9090/targets 确认 targets UP
```

## 面试演示流程

```
1. kubectl apply -k infra/k8s/base/        # 10s — 展示 Kustomize 分层
2. kubectl apply -k infra/k8s/services/    # 60s — 展示 8 个服务
3. kubectl apply -k infra/k8s/istio/       # 10s — 展示服务网格路由
4. kubectl apply -k infra/k8s/monitoring/  # 30s — 展示可观测性
5. kubectl get pods -n ehs-system -w       # 实时 — 展示 Pod 启动过程
6. 打开 Grafana 仪表板                      # 展示 6 个监控面板
7. 打开 LangFuse 查看 Trace                 # 展示 LLM 调用链
8. 打开 MLflow 查看实验                     # 展示模型对比
```
