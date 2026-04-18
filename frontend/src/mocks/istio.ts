import { ServiceNode, ServiceEdge } from './types';

export const istioNodes: ServiceNode[] = [
  { id: 'gateway', label: 'Istio Gateway', type: 'gateway', port: 80, protocol: 'HTTP', mtls: true, circuitBreaker: 'healthy', sidecar: true },
  { id: 'java-backend', label: 'Java Backend', type: 'backend', port: 8080, protocol: 'HTTP/gRPC', mtls: true, circuitBreaker: 'healthy', sidecar: true },
  { id: 'ai-service', label: 'Python AI', type: 'ai', port: 8000, protocol: 'HTTP/gRPC', mtls: true, circuitBreaker: 'healthy', sidecar: true },
  { id: 'frontend', label: 'Frontend', type: 'frontend', port: 80, protocol: 'HTTP', mtls: true, circuitBreaker: 'healthy', sidecar: true },
  { id: 'elasticsearch', label: 'Elasticsearch', type: 'database', port: 9200, protocol: 'HTTP', mtls: false, circuitBreaker: 'healthy', sidecar: false },
  { id: 'milvus', label: 'Milvus', type: 'vector', port: 19530, protocol: 'gRPC', mtls: false, circuitBreaker: 'healthy', sidecar: false },
  { id: 'neo4j', label: 'Neo4j', type: 'database', port: 7687, protocol: 'Bolt', mtls: false, circuitBreaker: 'healthy', sidecar: false },
  { id: 'postgres', label: 'PostgreSQL', type: 'database', port: 5432, protocol: 'TCP', mtls: false, circuitBreaker: 'healthy', sidecar: false },
  { id: 'redis', label: 'Redis', type: 'cache', port: 6379, protocol: 'TCP', mtls: false, circuitBreaker: 'healthy', sidecar: false },
];

export const istioEdges: ServiceEdge[] = [
  { source: 'gateway', target: 'java-backend', mtls: true, traffic: 'high' },
  { source: 'gateway', target: 'ai-service', mtls: true, traffic: 'medium' },
  { source: 'gateway', target: 'frontend', mtls: true, traffic: 'high' },
  { source: 'java-backend', target: 'ai-service', mtls: true, traffic: 'high' },
  { source: 'ai-service', target: 'elasticsearch', mtls: false, traffic: 'medium' },
  { source: 'ai-service', target: 'milvus', mtls: false, traffic: 'medium' },
  { source: 'ai-service', target: 'neo4j', mtls: false, traffic: 'low' },
  { source: 'java-backend', target: 'postgres', mtls: false, traffic: 'medium' },
  { source: 'java-backend', target: 'redis', mtls: false, traffic: 'low' },
  { source: 'java-backend', target: 'elasticsearch', mtls: false, traffic: 'low' },
];

export interface RouteRule {
  match: string;
  destination: string;
  port: number;
  timeout?: string;
  retries?: number;
}

export const routeRules: RouteRule[] = [
  { match: '/api/ai/*', destination: 'ai-service', port: 8000, timeout: '30s', retries: 3 },
  { match: '/api/*', destination: 'java-backend', port: 8080, timeout: '10s', retries: 2 },
  { match: '/*', destination: 'frontend', port: 80 },
];
