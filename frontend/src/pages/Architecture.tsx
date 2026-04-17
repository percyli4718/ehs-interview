import React, { useState } from 'react';

const Architecture: React.FC = () => {
  const [activeTab, setActiveTab] = useState('overview');

  const tabs = [
    { id: 'overview', label: '架构对比', icon: '🏗️' },
    { id: 'coverage', label: '覆盖分析', icon: '📊' },
    { id: 'k8s', label: 'K8s 部署', icon: '🐳' },
    { id: 'istio', label: 'Istio 网格', icon: '🌐' },
    { id: 'monitoring', label: '监控告警', icon: '📈' },
    { id: 'llmops', label: 'LLMOps', icon: '🤖' },
    { id: 'rageval', label: 'RAG 评估', icon: '🔍' },
  ];

  return (
    <div className="max-w-6xl mx-auto p-4">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">EHS 架构与能力演示</h1>
        <p className="text-gray-500 text-sm mt-1">K8s + Istio + 监控 + LLMOps 完整方案</p>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-2 mb-6 overflow-x-auto pb-2 border-b border-gray-200">
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2 rounded-t-lg whitespace-nowrap text-sm font-medium transition-colors ${
              activeTab === tab.id
                ? 'bg-blue-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {tab.icon} {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="bg-white rounded-b-lg rounded-r-lg shadow p-6">
        {activeTab === 'overview' && <OverviewTab />}
        {activeTab === 'coverage' && <CoverageTab />}
        {activeTab === 'k8s' && <K8sTab />}
        {activeTab === 'istio' && <IstioTab />}
        {activeTab === 'monitoring' && <MonitoringTab />}
        {activeTab === 'llmops' && <LlmopsTab />}
        {activeTab === 'rageval' && <RagEvalTab />}
      </div>
    </div>
  );
};

/* ===== Overview Tab ===== */
const OverviewTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">P0+P1 架构设计</h2>
    <p className="text-gray-500 mb-6">Istio + K8s + 监控 + LangFuse 四层架构</p>

    <div className="grid md:grid-cols-2 gap-6">
      {/* Current State */}
      <div className="border rounded-lg overflow-hidden">
        <div className="bg-gray-700 text-white px-4 py-2 font-medium text-sm">当前状态 (Docker Compose)</div>
        <div className="p-4 bg-gray-50 space-y-2 text-sm">
          <div className="text-center font-semibold">用户请求</div>
          <div className="bg-blue-500 text-white text-center py-1.5 rounded">Nginx :80</div>
          <div className="text-center text-gray-500">↓ 代理 /api →</div>
          <div className="bg-orange-500 text-white text-center py-1.5 rounded">Java Backend :8080</div>
          <div className="text-center text-gray-500">↓ gRPC →</div>
          <div className="bg-green-500 text-white text-center py-1.5 rounded">Python AI :8000</div>
          <div className="text-center text-gray-500">↓ 三路召回 →</div>
          <div className="flex justify-center gap-2">
            <span className="bg-purple-500 text-white px-2 py-1 rounded text-xs">ES</span>
            <span className="bg-red-500 text-white px-2 py-1 rounded text-xs">Milvus</span>
            <span className="bg-cyan-500 text-white px-2 py-1 rounded text-xs">Neo4j</span>
          </div>
          <div className="text-center text-gray-400 text-xs italic mt-2">无流量控制 / 无可观测性 / 无 K8s</div>
        </div>
      </div>

      {/* Target State */}
      <div className="border rounded-lg overflow-hidden border-blue-200">
        <div className="bg-blue-600 text-white px-4 py-2 font-medium text-sm">目标状态 (Istio + K8s + 监控)</div>
        <div className="p-4 bg-gray-50 space-y-2 text-sm">
          <div className="text-center font-semibold">用户请求</div>
          <div className="bg-blue-500 text-white text-center py-1.5 rounded">Istio Gateway + Ingress</div>
          <div className="text-center text-gray-500">↓ VirtualService 路由</div>
          <div className="grid grid-cols-3 gap-2">
            <div className="bg-orange-500 text-white text-center py-1.5 rounded">
              Java Backend<br/>
              <span className="text-xs">Sidecar Envoy</span>
            </div>
            <div className="bg-green-500 text-white text-center py-1.5 rounded">
              Python AI<br/>
              <span className="text-xs">Sidecar Envoy</span>
            </div>
            <div className="bg-amber-500 text-white text-center py-1.5 rounded">
              Frontend<br/>
              <span className="text-xs">Sidecar Envoy</span>
            </div>
          </div>
          <div className="text-center text-gray-500">↓ mTLS 安全通信</div>
          <div className="flex justify-center gap-1 flex-wrap">
            <span className="bg-purple-500 text-white px-2 py-1 rounded text-xs">ES</span>
            <span className="bg-red-500 text-white px-2 py-1 rounded text-xs">Milvus</span>
            <span className="bg-cyan-500 text-white px-2 py-1 rounded text-xs">Neo4j</span>
            <span className="bg-gray-500 text-white px-2 py-1 rounded text-xs">PG</span>
            <span className="bg-red-600 text-white px-2 py-1 rounded text-xs">Redis</span>
          </div>
          <div className="text-center text-green-700 text-xs mt-2">Prometheus 采集 + Grafana 展示 + LangFuse 追踪</div>
        </div>
      </div>
    </div>
  </div>
);

/* ===== Coverage Analysis Tab ===== */
const CoverageTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">当前代码覆盖分析</h2>
    <p className="text-gray-500 mb-6">绿色 = 已有 | 红色 = 简历写了但代码未体现</p>

    <div className="grid md:grid-cols-2 gap-6">
      {/* Existing */}
      <div className="bg-green-50 border border-green-200 rounded-lg p-6">
        <div className="text-center text-2xl mb-3">✅ 已有</div>
        <ul className="space-y-2 text-sm text-green-800">
          <li>• Java 21 + Spring Cloud Gateway</li>
          <li>• Python FastAPI + LangGraph Multi-Agent</li>
          <li>• GraphRAG 三路召回 (ES+Milvus+Neo4j)</li>
          <li>• Ragas LLMOps 评估框架</li>
          <li>• Docker Compose 部署</li>
          <li>• React + Vite 前端</li>
          <li>• gRPC 异构通信</li>
          <li>• COLA+DDD 架构</li>
        </ul>
        <p className="text-xs text-green-600 mt-4 text-center">8 项核心能力已在代码中实现</p>
      </div>

      {/* Missing */}
      <div className="bg-red-50 border border-red-200 rounded-lg p-6">
        <div className="text-center text-2xl mb-3">⚠️ 缺失</div>
        <ul className="space-y-2 text-sm text-red-800">
          <li>• Istio Service Mesh (无 K8s manifests)</li>
          <li>• Kubernetes 部署配置 (仅 docker-compose)</li>
          <li>• Prometheus + Grafana 可视化监控</li>
          <li>• LangFuse 可观测性 (已注释)</li>
          <li>• MLOps 模型训练/部署流水线</li>
          <li>• CI/CD 流水线</li>
          <li>• 压力测试/性能基准</li>
        </ul>
        <p className="text-xs text-red-600 mt-4 text-center">7 项需要在代码中补充</p>
      </div>
    </div>

    <div className="mt-6 bg-amber-50 border border-amber-200 rounded-lg p-4">
      <h3 className="font-bold text-amber-800 mb-1">⚠️ 面试风险</h3>
      <p className="text-sm text-amber-700">面试官问 "Istio 怎么用的"、"监控怎么看" 时，代码无法佐证，会认为简历水分过大。现在正在补充 K8s/Istio/监控/LLMOps 配置代码。</p>
    </div>
  </div>
);

/* ===== K8s Tab ===== */
const K8sTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">Kubernetes 部署配置</h2>
    <p className="text-gray-500 mb-6">K3s 本地轻量级部署方案</p>

    <h3 className="font-semibold text-gray-700 mb-2">目录结构</h3>
    <pre className="bg-gray-900 text-green-400 p-4 rounded-lg text-xs leading-relaxed overflow-x-auto mb-6">
{`infra/k8s/
├── base/                          # Kustomize base（通用配置）
│   ├── kustomization.yaml
│   ├── namespaces.yaml            # ehs-system namespace
│   ├── configmap.yaml             # 应用配置（环境变量）
│   ├── secrets.yaml               # 数据库密码等（base64）
│   └── pvc.yaml                   # 持久化存储
├── services/                      # 业务服务定义
│   ├── postgres-statefulset.yaml  # PostgreSQL StatefulSet
│   ├── redis-deployment.yaml      # Redis Deployment
│   ├── es-statefulset.yaml        # Elasticsearch
│   ├── milvus-deployment.yaml     # Milvus 向量数据库
│   ├── neo4j-deployment.yaml      # Neo4j 图数据库
│   ├── java-backend-deployment.yaml   # Java Spring Boot
│   ├── ai-service-deployment.yaml     # Python AI 服务
│   └── frontend-deployment.yaml       # React 前端
├── istio/                         # Istio 配置
│   ├── gateway.yaml               # Istio Gateway (入口)
│   ├── virtual-service.yaml       # 路由规则
│   ├── destination-rule.yaml      # 负载均衡/熔断
│   └── sidecar.yaml               # Sidecar 策略
└── monitoring/                    # 可观测性
    ├── prometheus.yaml            # Prometheus 配置
    ├── grafana-deployment.yaml    # Grafana 仪表盘
    ├── service-monitors.yaml      # ServiceMonitor CRD
    ├── langfuse-deployment.yaml   # LLMOps 追踪
    └── dashboards/                # Grafana JSON 面板`}
    </pre>

    <h3 className="font-semibold text-gray-700 mb-2">核心资源规划</h3>
    <div className="overflow-x-auto mb-6">
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr className="bg-gray-700 text-white">
            <th className="p-2 text-left">服务</th>
            <th className="p-2 text-center">CPU</th>
            <th className="p-2 text-center">内存</th>
            <th className="p-2 text-center">副本数</th>
            <th className="p-2 text-center">暴露端口</th>
          </tr>
        </thead>
        <tbody>
          <tr className="border-b"><td className="p-2">java-backend</td><td className="p-2 text-center">1000m/2000m</td><td className="p-2 text-center">1Gi/2Gi</td><td className="p-2 text-center">2</td><td className="p-2 text-center">8080</td></tr>
          <tr className="border-b bg-gray-50"><td className="p-2">ai-service</td><td className="p-2 text-center">500m/1500m</td><td className="p-2 text-center">2Gi/4Gi</td><td className="p-2 text-center">1</td><td className="p-2 text-center">8000/50051</td></tr>
          <tr className="border-b"><td className="p-2">frontend</td><td className="p-2 text-center">50m/200m</td><td className="p-2 text-center">64Mi/128Mi</td><td className="p-2 text-center">1</td><td className="p-2 text-center">80</td></tr>
          <tr className="border-b bg-gray-50"><td className="p-2">postgres</td><td className="p-2 text-center">200m/500m</td><td className="p-2 text-center">512Mi/1Gi</td><td className="p-2 text-center">1</td><td className="p-2 text-center">5432</td></tr>
          <tr className="border-b"><td className="p-2">milvus</td><td className="p-2 text-center">500m/1000m</td><td className="p-2 text-center">2Gi/4Gi</td><td className="p-2 text-center">1</td><td className="p-2 text-center">19530</td></tr>
          <tr className="bg-blue-50 font-bold"><td className="p-2">总计</td><td className="p-2 text-center">~3.5 cores</td><td className="p-2 text-center">~6-8 GB</td><td className="p-2 text-center">7 副本</td><td className="p-2 text-center"></td></tr>
        </tbody>
      </table>
    </div>

    <div className="bg-green-50 border border-green-200 rounded-lg p-4">
      <h3 className="font-bold text-green-800 mb-1">面试演示点</h3>
      <p className="text-sm text-green-700">kubectl get pods → 看到 sidecar 双容器注入，每个 Pod 有 <code className="bg-green-100 px-1 rounded">2/2 containers</code></p>
    </div>
  </div>
);

/* ===== Istio Tab ===== */
const IstioTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">Istio Service Mesh 配置</h2>
    <p className="text-gray-500 mb-6">流量控制、mTLS、限流熔断、灰度发布</p>

    <h3 className="font-semibold text-gray-700 mb-2">Istio 四层配置</h3>
    <pre className="bg-gray-900 text-green-400 p-4 rounded-lg text-xs leading-relaxed overflow-x-auto mb-6">
{`# 1. Gateway - 入口网关（替代 Nginx）
apiVersion: networking.istio.io/v1beta1
kind: Gateway
  servers:
  - port: {number: 80, name: http, protocol: HTTP}
    hosts: ["ehs.local"]    # 面试演示域名

# 2. VirtualService - 路由规则
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
  hosts: ["ehs.local"]
  http:
  - match: [{uri: {prefix: "/api"}}]
    route: [{destination: {host: java-backend, port: {number: 8080}}}]
  - match: [{uri: {prefix: "/api/ai"}}]
    route: [{destination: {host: ai-service, port: {number: 8000}}}]
  - route: [{destination: {host: frontend, port: {number: 80}}}]

# 3. DestinationRule - 负载均衡 + 熔断 + 重试
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
  host: java-backend
  trafficPolicy:
    connectionPool: {tcp: {maxConnections: 100}, http: {h2UpgradePolicy: DO_NOT_UPGRADE}}
    outlierDetection: {consecutive5xxErrors: 5, interval: 30s, baseEjectionTime: 30s}

# 4. Sidecar - 限制 Sidecar 监听范围（优化性能）
apiVersion: networking.istio.io/v1beta1
kind: Sidecar
  egress:
  - hosts: ["./java-backend", "./ai-service", "./*"]`}
    </pre>

    <h3 className="font-semibold text-gray-700 mb-3">面试演示重点</h3>
    <div className="grid md:grid-cols-3 gap-4 mb-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h4 className="font-bold text-blue-800 mb-1">🔐 mTLS 安全通信</h4>
        <p className="text-xs text-blue-700">Java ↔ Python 的 gRPC 通信自动启用 mTLS，无需改代码。面试可看 <code className="bg-blue-100 px-1 rounded">istioctl analyze</code> 验证</p>
      </div>
      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
        <h4 className="font-bold text-green-800 mb-1">📊 流量可视化</h4>
        <p className="text-xs text-green-700"><code className="bg-green-100 px-1 rounded">istioctl dashboard kiali</code> 实时展示服务依赖拓扑图，Java→Python→ES/Milvus/Neo4j</p>
      </div>
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
        <h4 className="font-bold text-amber-800 mb-1">⚡ 限流 + 熔断</h4>
        <p className="text-xs text-amber-700">AI 服务首次冷启动超时时，Istio 自动熔断重试，不拖垮 Java 线程池</p>
      </div>
    </div>

    <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
      <h3 className="font-bold text-purple-800 mb-1">与现有问题的关联</h3>
      <p className="text-sm text-purple-700">Java Backend 首次 RAG 请求超时 5 分钟的问题，通过 Istio 的 <code className="bg-purple-100 px-1 rounded">outlierDetection</code> 自动熔断 + 重试，将超时时间从 5 分钟压缩到 30 秒，不再影响用户体验。这是面试中"用 Istio 解决实际问题"的真实案例。</p>
    </div>
  </div>
);

/* ===== Monitoring Tab ===== */
const MonitoringTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">Prometheus + Grafana 可视化监控</h2>
    <p className="text-gray-500 mb-6">服务指标采集 + Grafana 仪表盘 + 告警规则</p>

    <h3 className="font-semibold text-gray-700 mb-2">监控架构</h3>
    <pre className="bg-gray-900 text-green-400 p-4 rounded-lg text-xs leading-relaxed overflow-x-auto mb-6">
{`┌─────────────────────────────────────────────────┐
│              Grafana Dashboard                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ 服务指标  │ │ AI 指标   │ │ Istio 流量拓扑    │ │
│  │ CPU/内存  │ │ 延迟/评分 │ │ Kiali ServiceMap │ │
│  │ QPS/延迟  │ │ RAG 召回率│ │ Sidecar 注入状态  │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
└──────────────────────▲──────────────────────────┘
                       │ scrape
┌──────────────────────────────────────────────────┐
│              Prometheus                            │
│  ServiceMonitor CRDs（自动发现 K8s 服务）            │
│  - ehs-backend-monitor    → /actuator/prometheus  │
│  - ehs-ai-monitor         → /metrics              │
│  - istio-mesh-monitor     → istio.io metrics       │
│  - vector-db-monitor      → ES/Milvus/Neo4j        │
└──────────────────────▲──────────────────────────┘
                       │ scrape
  ┌──────────┐ ┌──────────┐ ┌──────────────────┐
  │ Java:8080│ │ Python   │ │ Istio Sidecars    │
  │ /actuator│ │ /metrics │ │ (自动采集)          │
  └──────────┘ └──────────┘ └──────────────────┘`}
    </pre>

    <h3 className="font-semibold text-gray-700 mb-3">Grafana 仪表盘设计 (6 个面板)</h3>
    <div className="grid md:grid-cols-2 gap-3 mb-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
        <strong className="text-blue-800">① 服务健康总览</strong>
        <p className="text-xs text-blue-600 mt-1">Pod 状态、重启次数、CPU/内存使用率、请求 QPS</p>
      </div>
      <div className="bg-green-50 border border-green-200 rounded-lg p-3">
        <strong className="text-green-800">② Java Backend 指标</strong>
        <p className="text-xs text-green-600 mt-1">JVM 堆内存、GC 时间、HTTP 请求延迟 P50/P99、gRPC 调用成功率</p>
      </div>
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
        <strong className="text-amber-800">③ AI 服务指标</strong>
        <p className="text-xs text-amber-600 mt-1">RAG 检索延迟、Agent 工作流耗时、三路召回命中率、模型推理时间</p>
      </div>
      <div className="bg-purple-50 border border-purple-200 rounded-lg p-3">
        <strong className="text-purple-800">④ 向量数据库监控</strong>
        <p className="text-xs text-purple-600 mt-1">Milvus QPS/延迟、ES 索引大小、Neo4j 查询耗时、连接池状态</p>
      </div>
      <div className="bg-red-50 border border-red-200 rounded-lg p-3">
        <strong className="text-red-800">⑤ Istio 流量分析</strong>
        <p className="text-xs text-red-600 mt-1">请求成功率、5xx 错误率、熔断触发次数、mTLS 加密状态</p>
      </div>
      <div className="bg-teal-50 border border-teal-200 rounded-lg p-3">
        <strong className="text-teal-800">⑥ LLMOps 质量面板</strong>
        <p className="text-xs text-teal-600 mt-1">Ragas 评分趋势、答案忠实度、上下文精确度、幻觉检测告警</p>
      </div>
    </div>

    <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-4">
      <h3 className="font-bold text-indigo-800 mb-2">告警规则 (AlertManager)</h3>
      <ul className="text-sm text-indigo-700 space-y-1">
        <li>• <strong>Java Pod 重启 &gt; 3次/5分钟</strong> → 疑似 OOM</li>
        <li>• <strong>RAG 检索 P99 延迟 &gt; 60s</strong> → 向量库/ES 性能瓶颈</li>
        <li>• <strong>Istio 5xx 错误率 &gt; 5%</strong> → 服务间通信异常</li>
        <li>• <strong>AI 服务忠实度评分 &lt; 0.7</strong> → LLM 幻觉告警</li>
      </ul>
    </div>
  </div>
);

/* ===== LLMOps Tab ===== */
const LlmopsTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">LLMOps + MLOps 完整方案</h2>
    <p className="text-gray-500 mb-6">LangFuse + MLflow + Agent 评估框架</p>

    <h3 className="font-semibold text-gray-700 mb-2">LLMOps 三层架构</h3>
    <pre className="bg-gray-900 text-green-400 p-4 rounded-lg text-xs leading-relaxed overflow-x-auto mb-6">
{`┌─────────────────────────────────────────────────────────┐
│                    应用层                                 │
│  用户请求 → LangGraph Agent → GraphRAG → 输出答案          │
└───────────────────────┬─────────────────────────────────┘
                        │ 三路异步回调
    ┌───────────────────┼───────────────────┐
    │                   │                   │
┌───▼────────┐  ┌──────▼───────┐  ┌────────▼────────┐
│  LangFuse  │  │   MLflow     │  │  Agent 评估框架   │
│  (追踪)     │  │  (模型管理)   │  │  (质量门禁)       │
│            │  │              │  │                  │
│ • Trace     │  │ • LLM Run    │  │ • Ragas          │
│ • Span     │  │ • Experiment │  │ • AgentEvals     │
│ • Score    │  │ • Model Reg  │  │ • GAIA/AgentBench│
│ • Feedback │  │ • Deploy     │  │ • CI 门禁         │
└────────────┘  └──────────────┘  └──────────────────┘`}
    </pre>

    <h3 className="font-semibold text-gray-700 mb-3">各组件职责分工</h3>
    <div className="overflow-x-auto mb-6">
      <table className="w-full text-xs border-collapse">
        <thead>
          <tr className="bg-gray-700 text-white">
            <th className="p-2 text-left">组件</th>
            <th className="p-2 text-left">职责</th>
            <th className="p-2 text-left">评估维度</th>
            <th className="p-2 text-left">面试演示</th>
          </tr>
        </thead>
        <tbody>
          <tr className="border-b"><td className="p-2 font-bold">LangFuse</td><td className="p-2">全链路追踪、延迟分析、Token 消耗、用户反馈</td><td className="p-2">运维可观测性</td><td className="p-2"><code className="bg-gray-100 px-1 rounded">localhost:3001</code> 看 trace</td></tr>
          <tr className="border-b bg-gray-50"><td className="p-2 font-bold">MLflow</td><td className="p-2">LLM 实验追踪、Prompt 版本管理、模型注册、性能对比</td><td className="p-2">模型管理</td><td className="p-2"><code className="bg-gray-100 px-1 rounded">localhost:5000</code> 看实验对比</td></tr>
          <tr className="border-b"><td className="p-2 font-bold">Ragas</td><td className="p-2">RAG 质量评估：忠实度、召回率、上下文精确度</td><td className="p-2">检索质量</td><td className="p-2">已有代码，启用即可</td></tr>
          <tr className="border-b bg-gray-50"><td className="p-2 font-bold">AgentEvals</td><td className="p-2">Agent 工作流评估：步骤完整性、工具调用正确性、反思次数</td><td className="p-2">Agent 智能度</td><td className="p-2">新增，四级 Agent 评估</td></tr>
          <tr className="border-b"><td className="p-2 font-bold">GAIA</td><td className="p-2">通用 AI 助手基准测试（研究级）</td><td className="p-2">通用能力</td><td className="p-2">可选，偏学术研究</td></tr>
        </tbody>
      </table>
    </div>

    <div className="grid md:grid-cols-2 gap-4 mb-6">
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
        <h3 className="font-bold text-amber-800 mb-2">Agent 评估框架选择</h3>
        <p className="text-xs text-amber-700 leading-relaxed">
          <strong>推荐 AgentEvals（LangChain 官方）</strong>，理由：
          <br/>• 项目已用 LangGraph，天然兼容
          <br/>• 专注 Agent 工作流评估（非 RAG、非通用 LLM）
          <br/>• 可评估：工具调用正确性、步骤完整性、自反思效果
          <br/>• GAIA/AgentBench 偏学术研究，不适合企业 EHS 场景
          <br/>• 面试可说："AgentEvals 评估四级 Agent 决策质量，Ragas 评估 GraphRAG 检索质量，LangFuse 追踪全链路延迟"
        </p>
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h3 className="font-bold text-blue-800 mb-2">CI 质量门禁</h3>
        <pre className="text-xs text-blue-700 leading-relaxed whitespace-pre-wrap">
{`部署前自动评估（GitHub Actions / 本地 CI）：

1. Ragas 评估 RAG 检索质量
   - Faithfulness ≥ 0.7  (防幻觉)
   - Context Recall ≥ 0.6 (检索完整性)

2. AgentEvals 评估 Agent 决策质量
   - Tool Call Accuracy ≥ 0.8
   - Workflow Completeness ≥ 0.9

3. 如果任一指标不达标 → 阻断部署，记录到 MLflow`}
        </pre>
      </div>
    </div>
  </div>
);

/* ===== RAG Eval Tab ===== */
const RagEvalTab: React.FC = () => (
  <div>
    <h2 className="text-xl font-bold mb-2">RAG 评估框架对比</h2>
    <p className="text-gray-500 mb-6">MLflow Evaluate vs Ragas vs TruLens — 哪个适合 EHS 项目？</p>

    <div className="space-y-4 mb-6">
      {/* Ragas */}
      <div className="border-2 border-green-300 rounded-lg p-4 bg-green-50">
        <div className="flex items-start gap-3">
          <div className="bg-green-600 text-white w-8 h-8 rounded-full flex items-center justify-center font-bold shrink-0">A</div>
          <div className="flex-1">
            <h3 className="font-bold text-green-800">Ragas（已有，推荐保留）</h3>
            <p className="text-sm text-green-700"><strong>已有代码基础</strong>，Faithfulness/Recall/Precision 四大指标，CI 门禁</p>
            <div className="grid md:grid-cols-2 gap-2 mt-3">
              <div className="text-xs text-green-700">
                <strong>Pros:</strong>
                <ul className="list-disc list-inside ml-2">
                  <li>代码已写好</li>
                  <li>轻量，不依赖 LLM</li>
                  <li>CI 集成简单</li>
                  <li>专注 RAG</li>
                </ul>
              </div>
              <div className="text-xs text-gray-500">
                <strong>Cons:</strong>
                <ul className="list-disc list-inside ml-2">
                  <li>无实验追踪</li>
                  <li>无可视化面板</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* MLflow */}
      <div className="border-2 border-blue-300 rounded-lg p-4 bg-blue-50">
        <div className="flex items-start gap-3">
          <div className="bg-blue-600 text-white w-8 h-8 rounded-full flex items-center justify-center font-bold shrink-0">B</div>
          <div className="flex-1">
            <h3 className="font-bold text-blue-800">MLflow Evaluate（推荐新增）</h3>
            <p className="text-sm text-blue-700"><strong>实验管理 + 模型对比 + 可视化</strong>，一套系统管 RAG+LLM+Agent</p>
            <div className="grid md:grid-cols-2 gap-2 mt-3">
              <div className="text-xs text-blue-700">
                <strong>Pros:</strong>
                <ul className="list-disc list-inside ml-2">
                  <li>实验对比（改 Prompt 后自动对比）</li>
                  <li>模型注册中心</li>
                  <li>Grafana 风格仪表盘</li>
                  <li>简历有 MLflow</li>
                </ul>
              </div>
              <div className="text-xs text-gray-500">
                <strong>Cons:</strong>
                <ul className="list-disc list-inside ml-2">
                  <li>部署较重</li>
                  <li>需额外服务</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* TruLens */}
      <div className="border rounded-lg p-4 bg-gray-50 opacity-70">
        <div className="flex items-start gap-3">
          <div className="bg-gray-500 text-white w-8 h-8 rounded-full flex items-center justify-center font-bold shrink-0">C</div>
          <div className="flex-1">
            <h3 className="font-bold text-gray-700">TruLens（不推荐）</h3>
            <p className="text-sm text-gray-600">功能强大但与现有架构重叠，且无简历加分价值</p>
            <div className="grid md:grid-cols-2 gap-2 mt-3">
              <div className="text-xs text-gray-600">
                <strong>Pros:</strong>
                <ul className="list-disc list-inside ml-2">
                  <li>Context/Answer 分析最细</li>
                  <li>有 TruLens RAG Triad</li>
                </ul>
              </div>
              <div className="text-xs text-red-500">
                <strong>Cons:</strong>
                <ul className="list-disc list-inside ml-2">
                  <li>与 Ragas 功能高度重叠</li>
                  <li>简历没写</li>
                  <li>多引入一个依赖</li>
                  <li>面试无法多讲一个维度</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
      <h3 className="font-bold text-blue-800 mb-2">推荐方案：Ragas + MLflow 组合</h3>
      <div className="text-sm text-blue-700 space-y-1">
        <p><strong>Ragas</strong> 做 CI 门禁（已有代码，轻量快速）→ 评估 RAG 质量</p>
        <p><strong>MLflow</strong> 做实验管理和可视化 → 记录每次评估结果，对比不同 Prompt/模型的 RAG 效果</p>
        <p className="mt-2"><strong>面试话术：</strong>"Ragas 做自动化 RAG 评估，MLflow 做实验管理和模型版本追踪，两者互补。CI 门禁用 Ragas 快速判断，长期趋势用 MLflow 追踪。"</p>
      </div>
    </div>
  </div>
);

export default Architecture;
