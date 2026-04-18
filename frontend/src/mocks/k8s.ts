import { Pod, K8sResource } from './types';

export const pods: Pod[] = [
  { name: 'java-backend-7f8b9c6d5-abc12', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '450m', memory: '1.2Gi', containers: 2, labels: { component: 'java-backend', app: 'ehs' } },
  { name: 'java-backend-7f8b9c6d5-def34', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '380m', memory: '1.1Gi', containers: 2, labels: { component: 'java-backend', app: 'ehs' } },
  { name: 'ai-service-5c4d3b2a1-ghi56', namespace: 'ehs-system', status: 'Running', restarts: 1, age: '2d', cpu: '820m', memory: '2.8Gi', containers: 2, labels: { component: 'ai-service', app: 'ehs' } },
  { name: 'frontend-8a7b6c5d4-jkl78', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '30m', memory: '48Mi', containers: 2, labels: { component: 'frontend', app: 'ehs' } },
  { name: 'postgres-0', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '120m', memory: '380Mi', containers: 1, labels: { component: 'postgres', app: 'ehs' } },
  { name: 'redis-6f5e4d3c2-mno90', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '15m', memory: '28Mi', containers: 1, labels: { component: 'redis', app: 'ehs' } },
  { name: 'elasticsearch-0', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '350m', memory: '720Mi', containers: 1, labels: { component: 'elasticsearch', app: 'ehs' } },
  { name: 'milvus-7a6b5c4d3-pqr12', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '480m', memory: '1.8Gi', containers: 1, labels: { component: 'milvus', app: 'ehs' } },
  { name: 'neo4j-0', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '200m', memory: '650Mi', containers: 1, labels: { component: 'neo4j', app: 'ehs' } },
  { name: 'langfuse-9b8c7d6e5-stu34', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '180m', memory: '420Mi', containers: 2, labels: { component: 'langfuse', app: 'ehs' } },
  { name: 'mlflow-1a2b3c4d5-vwx56', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '90m', memory: '210Mi', containers: 2, labels: { component: 'mlflow', app: 'ehs' } },
  { name: 'prometheus-0', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '250m', memory: '560Mi', containers: 1, labels: { component: 'prometheus', app: 'ehs' } },
  { name: 'grafana-6e5f4a3b2-yza78', namespace: 'ehs-system', status: 'Running', restarts: 0, age: '2d', cpu: '60m', memory: '120Mi', containers: 1, labels: { component: 'grafana', app: 'ehs' } },
];

export const resources: K8sResource[] = [
  { service: 'java-backend', cpuRequest: '1000m', cpuLimit: '2000m', memoryRequest: '1Gi', memoryLimit: '2Gi', replicas: 2, port: '8080' },
  { service: 'ai-service', cpuRequest: '500m', cpuLimit: '1500m', memoryRequest: '2Gi', memoryLimit: '4Gi', replicas: 1, port: '8000/50051' },
  { service: 'frontend', cpuRequest: '50m', cpuLimit: '200m', memoryRequest: '64Mi', memoryLimit: '128Mi', replicas: 1, port: '80' },
  { service: 'postgres', cpuRequest: '200m', cpuLimit: '500m', memoryRequest: '512Mi', memoryLimit: '1Gi', replicas: 1, port: '5432' },
  { service: 'redis', cpuRequest: '50m', cpuLimit: '200m', memoryRequest: '64Mi', memoryLimit: '128Mi', replicas: 1, port: '6379' },
  { service: 'elasticsearch', cpuRequest: '500m', cpuLimit: '1000m', memoryRequest: '512Mi', memoryLimit: '1Gi', replicas: 1, port: '9200' },
  { service: 'milvus', cpuRequest: '500m', cpuLimit: '1000m', memoryRequest: '2Gi', memoryLimit: '4Gi', replicas: 1, port: '19530' },
  { service: 'neo4j', cpuRequest: '500m', cpuLimit: '1000m', memoryRequest: '1Gi', memoryLimit: '2Gi', replicas: 1, port: '7687' },
];

export const k8sDirTree = [
  { name: 'infra/k8s/', type: 'dir', children: [
    { name: 'base/', type: 'dir', children: [
      { name: 'kustomization.yaml', type: 'file' },
      { name: 'namespaces.yaml', type: 'file' },
      { name: 'configmap.yaml', type: 'file' },
      { name: 'secrets.yaml', type: 'file' },
      { name: 'pvc.yaml', type: 'file' },
    ]},
    { name: 'services/', type: 'dir', children: [
      { name: 'postgres-statefulset.yaml', type: 'file' },
      { name: 'redis-deployment.yaml', type: 'file' },
      { name: 'es-statefulset.yaml', type: 'file' },
      { name: 'milvus-deployment.yaml', type: 'file' },
      { name: 'neo4j-deployment.yaml', type: 'file' },
      { name: 'java-backend-deployment.yaml', type: 'file' },
      { name: 'ai-service-deployment.yaml', type: 'file' },
      { name: 'frontend-deployment.yaml', type: 'file' },
    ]},
    { name: 'istio/', type: 'dir', children: [
      { name: 'gateway.yaml', type: 'file' },
      { name: 'virtual-service.yaml', type: 'file' },
      { name: 'destination-rule.yaml', type: 'file' },
      { name: 'sidecar.yaml', type: 'file' },
    ]},
    { name: 'monitoring/', type: 'dir', children: [
      { name: 'prometheus.yaml', type: 'file' },
      { name: 'grafana-deployment.yaml', type: 'file' },
      { name: 'alert-rules.yaml', type: 'file' },
      { name: 'langfuse-deployment.yaml', type: 'file' },
      { name: 'mlflow-deployment.yaml', type: 'file' },
    ]},
  ]},
];
