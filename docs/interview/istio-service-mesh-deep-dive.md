# 面试深文：一文读懂 Istio Service Mesh 在 EHS 项目中的落地

> 目标读者：对 Service Mesh 不了解的面试官或初学者
> 面试场景：被问到"你们项目中服务治理怎么做？"、"为什么用 Istio？"

---

## 一、先搞懂一个概念：什么是 Service Mesh？

想象你开了一家连锁餐厅，有 10 个分店（微服务），每个分店之间需要通信（点单、送餐、结账）。

**没有 Service Mesh 之前**：每个分店的经理都需要自己处理：
- 怎么找到其他分店？（服务发现）
- 路堵了怎么办？（负载均衡）
- 对方分店关门了怎么应对？（熔断）
- 通信内容要不要加密？（mTLS）

**结果**：每个经理除了管餐厅，还要管通信逻辑，代码里塞满了重试、超时、熔断的逻辑。

**有了 Service Mesh 之后**：每个分店旁边配一个专业通信助理（Envoy Sidecar），经理只管做菜，通信的事全交给助理。

```
┌─────────────────────────────────────┐
│         你的业务代码（做菜）           │
│         Service A / Service B        │
└────────────────┬────────────────────┘
                 │ localhost 通信
┌────────────────▼────────────────────┐
│    Envoy Sidecar（通信助理）          │
│    - 服务发现  - 负载均衡            │
│    - 熔断降级  - mTLS 加密           │
│    - 流量拆分  - 指标采集            │
└────────────────┬────────────────────┘
                 │
              网络传输
```

这就是 Service Mesh 的核心思想：**把服务间通信的复杂性从业务代码中抽离出来，放到基础设施层处理。**

---

## 二、为什么 EHS 项目选择 Istio？

EHS 系统有 9 个微服务：

| 服务 | 职责 |
|------|------|
| ehs-ai-service | GraphRAG 检索、Agent 决策 |
| ehs-java-backend | 用户管理、工单、报表 |
| ehs-frontend | 管理后台 |
| elasticsearch | 全文检索 |
| milvus | 向量检索 |
| neo4j | 知识图谱 |
| postgres | 业务数据 |
| redis | 缓存 |
| langfuse | LLM 追踪 |

随着服务增多，我们面临的问题：

1. **服务间调用不可控**：AI 服务调后端超时，后端调 ES 也超时，没有统一的超时策略
2. **故障传播**：Neo4j 挂了，所有依赖它的服务跟着挂（雪崩）
3. **安全合规**：工厂园区数据要求传输加密，但逐个服务加 TLS 太慢
4. **灰度发布困难**：想先让 10% 流量走新版本 AI 服务，代码层实现复杂

Istio 一次性解决这 4 个问题。

---

## 三、我们在项目中的实际落地

### 3.1 整体架构

```
                    浏览器 / 移动端
                          │
                    ┌─────▼─────┐
                    │  Gateway  │  ← Istio 入口网关（替代 Nginx）
                    └─────┬─────┘
                          │
              ┌───────────┼───────────┐
              │           │           │
        ┌─────▼─────┐ ┌──▼────┐ ┌──▼──────┐
        │ AI Service│ │Backend│ │Frontend │  ← 每个 Pod 内有 Envoy Sidecar
        │ :8000     │ │:8080  │ │:80      │
        └───────────┘ └───────┘ └─────────┘
```

### 3.2 Gateway + VirtualService：流量路由

我们把原来 Nginx 的职责迁移到 Istio Gateway：

```yaml
# infra/k8s/istio/gateway.yaml
apiVersion: networking.istio.io/v1beta1
kind: Gateway
spec:
  servers:
  - port: { number: 80, name: http, protocol: HTTP }
    hosts: ["*"]
```

VirtualService 按路径分流：

```yaml
# infra/k8s/istio/virtual-service.yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
spec:
  http:
  - match: [{ uri: { prefix: /api/ai } }]
    route: [{ destination: { host: ehs-ai-service, port: { number: 8000 } } }]
    timeout: 300s    # AI 推理耗时长，给足超时
    retries: { attempts: 2, perTryTimeout: 150s }

  - match: [{ uri: { prefix: /api } }]
    route: [{ destination: { host: ehs-java-backend, port: { number: 8080 } }]
    timeout: 60s
    retries: { attempts: 3, perTryTimeout: 20s }
```

**面试亮点**：不同服务设置不同的超时和重试次数。AI 服务 300s 超时 + 2 次重试（推理可能慢但值得等），普通 API 60s + 3 次重试（快速失败）。

### 3.3 DestinationRule：负载均衡 + 熔断

```yaml
# infra/k8s/istio/destination-rule.yaml
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: ehs-ai-service
spec:
  host: ehs-ai-service
  trafficPolicy:
    connectionPool:
      tcp: { maxConnections: 50 }  # 限制并发连接数
    outlierDetection:
      consecutive5xxErrors: 5      # 连续 5 次 5xx 错误
      interval: 30s                # 每 30 秒检查一次
      maxEjectionPercent: 30       # 最多剔除 30% 的实例
```

**作用**：当某个 AI 服务实例连续返回 5xx 错误时，Istio 自动把它从负载均衡池中剔除 30 秒，流量自动转到健康实例。**这就是熔断，代码零改动。**

### 3.4 Sidecar：控制通信范围

```yaml
# infra/k8s/istio/sidecar.yaml
apiVersion: networking.istio.io/v1beta1
kind: Sidecar
spec:
  egress:
  - hosts:
    - "app/*"           # 只允许访问 app 命名空间的服务
    - "istio-system/*"  # 以及 istio 系统服务
```

**作用**：安全加固。AI 服务只能访问 app 命名空间内的服务，不能访问 kube-system 或其他无关服务。**最小权限原则。**

---

## 四、演示环境 vs 生产环境差异

| 维度 | 演示环境（笔记本） | 生产环境（工厂） |
|------|-------------------|-----------------|
| 集群 | K3s 单节点 | K8s 多节点（3 Master + N Worker） |
| Istio 控制平面 | demo profile（资源占用低） | production profile |
| 入口网关 | Nginx 替代 Istio Gateway | Istio IngressGateway |
| mTLS | 未启用 | STRICT 模式，全服务加密 |
| 金丝雀发布 | 配置存在但未验证 | VirtualService 权重分流 |

**面试话术**：
> "Istio 的配置层（Gateway、VirtualService、DestinationRule、Sidecar）全部在代码仓库中，Kustomize 编排可直接 apply。演示环境用 Nginx 替代入口网关是因为笔记本资源有限。生产环境使用 Istio 完整的 IngressGateway + STRICT mTLS + 金丝雀发布能力，配置文件无需修改。"

---

## 五、本地一键安装脚本

我们提供了 `scripts/istio-setup.sh`，原理：

```bash
# 1. 下载 istioctl
curl -L https://istio.io/downloadIstio | sh -

# 2. 安装控制平面（istiod）
istioctl install --set profile=demo -y

# 3. 给 app namespace 开启自动注入
kubectl label namespace app istio-injection=enabled --overwrite

# 4. 应用配置
kubectl apply -k infra/k8s/istio/
```

**核心原理**：istioctl 安装的是控制平面（istiod 部署在 istio-system 命名空间）。给 namespace 打标签后，K8s 的 MutatingAdmissionWebhook 会在每个新 Pod 创建时自动注入 Envoy Sidecar 容器。

---

## 六、面试高频追问

### Q: 为什么不用 Spring Cloud Gateway 或 Nginx？

**A**: Nginx 只能做 7 层负载均衡，不知道服务健康状态，不懂熔断。Spring Cloud Gateway 是代码级方案，每个服务都要引入依赖、配置超时重试策略。Istio 是基础设施级方案，业务代码完全不需要改动，运维团队统一管控。

### Q: Sidecar 会不会增加延迟？

**A**: 每次请求多一次 localhost 转发，增加约 1-3ms 延迟。在 EHS 场景中，AI 推理本身需要 500ms-5s，1-3ms 的 overhead 可以忽略不计。换来的是熔断、mTLS、可观测性这些 Nginx 做不到的能力。

### Q: 如果 Envoy 挂了怎么办？

**A**: Envoy 和业务容器在同一个 Pod 中。如果 Envoy 挂了，整个 Pod 会被 K8s 判定为 unhealthy 并重建。此外 Istio 支持多控制平面部署，istiod 本身也可以水平扩展避免单点。

---

## 七、关键文件索引

| 文件 | 作用 |
|------|------|
| `infra/k8s/istio/gateway.yaml` | 入口网关 |
| `infra/k8s/istio/virtual-service.yaml` | 流量路由规则 |
| `infra/k8s/istio/destination-rule.yaml` | 负载均衡 + 熔断 |
| `infra/k8s/istio/sidecar.yaml` | 通信范围限制 |
| `scripts/istio-setup.sh` | 一键安装脚本 |
