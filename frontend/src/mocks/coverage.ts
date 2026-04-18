import { CoverageItem } from './types';

export const coverageItems: CoverageItem[] = [
  {
    name: 'Java 21 + Spring Cloud Gateway',
    status: 'done',
    description: 'Java 后端使用 Spring Cloud Gateway 作为 API 网关',
    files: ['backend/'],
  },
  {
    name: 'Python FastAPI + LangGraph Multi-Agent',
    status: 'done',
    description: 'Python AI 服务使用 FastAPI + LangGraph 四级 Agent 编排',
    files: ['python/ai_service/'],
  },
  {
    name: 'GraphRAG 三路召回 (ES+Milvus+Neo4j)',
    status: 'done',
    description: 'Elasticsearch BM25 + Milvus 向量 + Neo4j 图谱三路召回',
    files: ['python/ai_service/server.py'],
  },
  {
    name: 'Ragas LLMOps 评估框架',
    status: 'done',
    description: 'Ragas 自动化 RAG 质量评估，CI 门禁集成',
    files: ['python/ai_service/evals/'],
  },
  {
    name: 'Docker Compose 部署',
    status: 'done',
    description: 'docker-compose.yml 编排全部服务',
    files: ['docker-compose.yml'],
  },
  {
    name: 'React + Vite 前端',
    status: 'done',
    description: 'React 18 + TypeScript + TailwindCSS + Vite 前端',
    files: ['frontend/'],
  },
  {
    name: 'gRPC 异构通信',
    status: 'done',
    description: 'Java ↔ Python gRPC 通信',
  },
  {
    name: 'COLA+DDD 架构',
    status: 'done',
    description: 'Java 后端使用 COLA 架构 + DDD 领域驱动设计',
    files: ['backend/'],
  },
  {
    name: 'Kubernetes 部署配置',
    status: 'in-progress',
    description: 'Kustomize 分层配置 (base → services → istio → monitoring)',
    details: ['infra/k8s/base/', 'infra/k8s/services/', 'infra/k8s/istio/', 'infra/k8s/monitoring/'],
    files: ['infra/k8s/'],
  },
  {
    name: 'Istio Service Mesh',
    status: 'in-progress',
    description: 'Gateway + VirtualService + DestinationRule + Sidecar',
    details: ['Gateway 入口', 'VirtualService 路由', 'DestinationRule 熔断', 'Sidecar 策略'],
    files: ['infra/k8s/istio/'],
  },
  {
    name: 'Prometheus + Grafana 监控',
    status: 'in-progress',
    description: 'Prometheus 指标采集 + Grafana 6 面板仪表盘',
    details: ['服务健康', 'Java 指标', 'AI 指标', '向量库监控', 'Istio 流量', 'LLMOps 质量'],
    files: ['infra/k8s/monitoring/'],
  },
  {
    name: 'LangFuse 可观测性',
    status: 'in-progress',
    description: '全链路 Trace + Span + 延迟分析 + Token 消耗',
    files: ['python/ai_service/server.py', 'infra/k8s/monitoring/langfuse-deployment.yaml'],
  },
  {
    name: 'MLflow 实验追踪',
    status: 'in-progress',
    description: 'LLM 实验管理 + Prompt 版本 + 模型注册',
    files: ['python/ai_service/evals/mlflow_tracker.py'],
  },
  {
    name: 'AgentEvals 评估框架',
    status: 'in-progress',
    description: '四级 Agent 工作流评估：工具调用/步骤完整性/反思',
    files: ['python/ai_service/evals/agent_evaluator.py'],
  },
  {
    name: 'CI/CD 流水线',
    status: 'missing',
    description: 'GitHub Actions 自动构建 + 测试 + 部署',
    details: ['Vite build', '单元测试', 'E2E 测试', 'Docker 构建', '部署'],
  },
  {
    name: '压力测试/性能基准',
    status: 'missing',
    description: 'Locust/k6 压力测试，RAG 延迟/吞吐基准',
    details: ['RAG 检索 P99 延迟', 'Agent 决策延迟', '并发用户数'],
  },
];
