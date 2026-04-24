export interface Pod {
  name: string;
  namespace: string;
  status: 'Running' | 'Pending' | 'CrashLoopBackOff' | 'Terminating';
  restarts: number;
  age: string;
  cpu: string;
  memory: string;
  containers: number;
  labels: Record<string, string>;
}

export interface ServiceNode {
  id: string;
  label: string;
  type: 'gateway' | 'backend' | 'ai' | 'frontend' | 'database' | 'cache' | 'vector';
  port: number;
  protocol: string;
  mtls: boolean;
  circuitBreaker: 'healthy' | 'half-open' | 'open';
  sidecar: boolean;
}

export interface ServiceEdge {
  source: string;
  target: string;
  mtls: boolean;
  traffic: 'high' | 'medium' | 'low';
}

export interface Alert {
  id: string;
  name: string;
  severity: 'critical' | 'warning' | 'info';
  status: 'firing' | 'resolved';
  timestamp: string;
  description: string;
}

export interface AlertRule {
  name: string;
  condition: string;
  threshold: string;
  severity: 'critical' | 'warning';
  duration: string;
}

export interface MetricPoint {
  time: string;
  value: number;
}

export interface Span {
  id: string;
  name: string;
  type: 'llm' | 'tool' | 'chain' | 'embedding' | 'rag';
  startTime: number;
  endTime: number;
  children?: Span[];
  metadata?: Record<string, string>;
  status: 'success' | 'error';
  input?: string;
  output?: string;
}

export interface Experiment {
  name: string;
  status: 'completed' | 'running' | 'failed';
  params: Record<string, string>;
  metrics: Record<string, number>;
  createdAt: string;
}

export interface EvalResult {
  id: string;
  timestamp: string;
  faithfulness: number;
  contextRecall: number;
  contextPrecision: number;
  answerRelevance: number;
  toolCallAccuracy: number;
  workflowCompleteness: number;
  passed: boolean;
}

export interface CoverageItem {
  name: string;
  status: 'done' | 'missing' | 'in-progress';
  description: string;
  details?: string[];
  files?: string[];
}

export interface K8sResource {
  service: string;
  cpuRequest: string;
  cpuLimit: string;
  memoryRequest: string;
  memoryLimit: string;
  replicas: number;
  port: string;
  storage?: string;
  gpu?: string;
}
