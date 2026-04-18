import { Alert, AlertRule, MetricPoint } from './types';

function generateTimeSeries(base: number, variance: number, points: number): MetricPoint[] {
  const now = Date.now();
  return Array.from({ length: points }, (_, i) => ({
    time: new Date(now - (points - i) * 60000).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
    value: base + (Math.random() - 0.5) * variance,
  }));
}

export const javaMetrics = {
  jvmHeap: generateTimeSeries(1200, 300, 60),
  gcTime: generateTimeSeries(15, 8, 60),
  httpLatencyP50: generateTimeSeries(45, 15, 60),
  httpLatencyP99: generateTimeSeries(180, 60, 60),
  grpcSuccess: generateTimeSeries(99.5, 0.5, 60),
  qps: generateTimeSeries(250, 80, 60),
};

export const aiMetrics = {
  ragLatency: generateTimeSeries(2500, 800, 60),
  agentWorkflowLatency: generateTimeSeries(5200, 1500, 60),
  esHitRate: generateTimeSeries(72, 8, 60),
  milvusHitRate: generateTimeSeries(68, 10, 60),
  neo4jHitRate: generateTimeSeries(55, 12, 60),
  modelInferenceTime: generateTimeSeries(800, 200, 60),
};

export const vectorDbMetrics = {
  milvusQps: generateTimeSeries(120, 40, 24),
  milvusLatency: generateTimeSeries(35, 12, 24),
  esIndexSize: generateTimeSeries(2400, 200, 24),
  neo4jQueryTime: generateTimeSeries(85, 25, 24),
};

export const istioTrafficMetrics = {
  successRate: generateTimeSeries(99.2, 1.0, 60),
  error5xx: generateTimeSeries(0.3, 0.5, 60),
  mtlsRate: Array.from({ length: 60 }, (_, i) => ({
    time: new Date(Date.now() - (60 - i) * 60000).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
    value: 100,
  })),
};

export const ragasMetrics = {
  faithfulness: generateTimeSeries(0.82, 0.08, 24),
  contextRecall: generateTimeSeries(0.75, 0.1, 24),
  contextPrecision: generateTimeSeries(0.78, 0.09, 24),
  answerRelevance: generateTimeSeries(0.85, 0.07, 24),
};

export const alerts: Alert[] = [
  { id: '1', name: 'Java Pod Frequent Restarts', severity: 'critical', status: 'resolved', timestamp: '2026-04-17 10:23:15', description: 'java-backend-7f8b9c6d5-abc12 restarted 4 times in 5 minutes' },
  { id: '2', name: 'High RAG Latency', severity: 'warning', status: 'firing', timestamp: '2026-04-17 14:05:42', description: 'RAG retrieval P99 latency exceeded 60s threshold (current: 78s)' },
  { id: '3', name: 'High 5xx Error Rate', severity: 'critical', status: 'resolved', timestamp: '2026-04-17 09:15:30', description: 'Istio 5xx error rate exceeded 5% (peak: 7.2%)' },
  { id: '4', name: 'LLM Faithfulness Low', severity: 'warning', status: 'firing', timestamp: '2026-04-17 14:10:00', description: 'AI service faithfulness score dropped below 0.7 (current: 0.68)' },
  { id: '5', name: 'Milvus Memory Pressure', severity: 'info', status: 'firing', timestamp: '2026-04-17 13:45:20', description: 'Milvus memory usage at 78% of limit' },
];

export const alertRules: AlertRule[] = [
  { name: 'JavaPodFrequentRestarts', condition: 'increase(kube_pod_container_status_restarts_total{namespace="ehs-system",container="java-backend"}[5m])', threshold: '> 3', severity: 'critical', duration: '5m' },
  { name: 'HighRagLatency', condition: 'histogram_quantile(0.99, rate(rag_retrieve_duration_seconds_bucket[5m]))', threshold: '> 60s', severity: 'warning', duration: '5m' },
  { name: 'High5xxErrorRate', condition: 'rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])', threshold: '> 5%', severity: 'critical', duration: '5m' },
  { name: 'LLMFaithfulnessLow', condition: 'agent_evals_faithfulness_score', threshold: '< 0.7', severity: 'warning', duration: '10m' },
];
