# EHS Dashboard Collection

This directory contains Grafana dashboard JSON exports for the EHS system.

## Planned Dashboards

| Dashboard | Description |
|-----------|-------------|
| `ehs-overview.json` | 系统总览：所有服务健康状态、QPS、延迟 |
| `rag-performance.json` | RAG 检索性能：P50/P95/P99 延迟、命中率、各数据源状态 |
| `agent-workflow.json` | Agent 工作流：各级决策耗时、成功率、迭代次数 |
| `llm-metrics.json` | LLM 指标：Token 用量、模型调用延迟、成本追踪 |
| `infra-resources.json` | 基础设施：Pod 资源使用率、重启次数、节点负载 |

## Importing Dashboards

```bash
# Once dashboards are created, import via Grafana API:
curl -X POST http://admin:ehs123456@localhost:3000/api/dashboards/import \
  -H "Content-Type: application/json" \
  -d @ehs-overview.json
```

## Adding Custom Dashboards

1. Create dashboard in Grafana UI
2. Export as JSON (Share -> Export)
3. Save to this directory with descriptive name
