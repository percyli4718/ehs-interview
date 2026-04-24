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
  { service: 'java-backend', cpuRequest: '1000m', cpuLimit: '2000m', memoryRequest: '1Gi', memoryLimit: '2Gi', replicas: 2, port: '8080', storage: '0', gpu: '0' },
  { service: 'ai-service', cpuRequest: '500m', cpuLimit: '1500m', memoryRequest: '2Gi', memoryLimit: '4Gi', replicas: 1, port: '8000/50051', storage: '0', gpu: '1 (NVIDIA T4 16G)' },
  { service: 'frontend', cpuRequest: '50m', cpuLimit: '200m', memoryRequest: '64Mi', memoryLimit: '128Mi', replicas: 1, port: '80', storage: '0', gpu: '0' },
  { service: 'postgres', cpuRequest: '200m', cpuLimit: '500m', memoryRequest: '512Mi', memoryLimit: '1Gi', replicas: 1, port: '5432', storage: '20Gi', gpu: '0' },
  { service: 'redis', cpuRequest: '50m', cpuLimit: '200m', memoryRequest: '64Mi', memoryLimit: '128Mi', replicas: 1, port: '6379', storage: '0', gpu: '0' },
  { service: 'elasticsearch', cpuRequest: '500m', cpuLimit: '1000m', memoryRequest: '1Gi', memoryLimit: '2Gi', replicas: 1, port: '9200', storage: '50Gi', gpu: '0' },
  { service: 'milvus', cpuRequest: '500m', cpuLimit: '2000m', memoryRequest: '4Gi', memoryLimit: '8Gi', replicas: 1, port: '19530', storage: '100Gi', gpu: '0' },
  { service: 'neo4j', cpuRequest: '500m', cpuLimit: '1000m', memoryRequest: '1Gi', memoryLimit: '2Gi', replicas: 1, port: '7687', storage: '20Gi', gpu: '0' },
  { service: 'langfuse', cpuRequest: '200m', cpuLimit: '500m', memoryRequest: '256Mi', memoryLimit: '512Mi', replicas: 1, port: '3000', storage: '10Gi', gpu: '0' },
  { service: 'mlflow', cpuRequest: '200m', cpuLimit: '500m', memoryRequest: '256Mi', memoryLimit: '512Mi', replicas: 1, port: '5000', storage: '20Gi', gpu: '0' },
  { service: 'prometheus', cpuRequest: '250m', cpuLimit: '500m', memoryRequest: '512Mi', memoryLimit: '1Gi', replicas: 1, port: '9090', storage: '50Gi', gpu: '0' },
  { service: 'grafana', cpuRequest: '50m', cpuLimit: '200m', memoryRequest: '128Mi', memoryLimit: '256Mi', replicas: 1, port: '3000', storage: '0', gpu: '0' },
  { service: 'k3s-server', cpuRequest: '500m', cpuLimit: '1000m', memoryRequest: '512Mi', memoryLimit: '1Gi', replicas: 1, port: '6443', storage: '10Gi', gpu: '0' },
  { service: 'coredns', cpuRequest: '50m', cpuLimit: '100m', memoryRequest: '64Mi', memoryLimit: '128Mi', replicas: 1, port: '53', storage: '0', gpu: '0' },
];

export const k8sDirTree = [
  { name: 'infra/k8s/', type: 'dir', children: [
    { name: 'base/', type: 'dir', children: [
      { name: 'kustomization.yaml', type: 'file', content_preview: `apiVersion: kustomize.config.k8s.io/v1beta1\nkind: Kustomization\nnamespace: ehs-system\nresources:\n  - namespaces.yaml\n  - configmap.yaml\n  - secrets.yaml\n  - pvc.yaml` },
      { name: 'namespaces.yaml', type: 'file', content_preview: `apiVersion: v1\nkind: Namespace\nmetadata:\n  name: ehs-system\n  labels:\n    istio-injection: enabled\n    app.kubernetes.io/managed-by: kustomize` },
      { name: 'configmap.yaml', type: 'file', content_preview: `apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: ehs-config\n  namespace: ehs-system\ndata:\n  DB_HOST: "postgres:5432"\n  REDIS_HOST: "redis:6379"` },
      { name: 'secrets.yaml', type: 'file', content_preview: `apiVersion: v1\nkind: Secret\nmetadata:\n  name: ehs-db-credentials\n  namespace: ehs-system\ntype: Opaque\n# Note: Use SOPS/SealedSecrets in production` },
      { name: 'pvc.yaml', type: 'file', content_preview: `apiVersion: v1\nkind: PersistentVolumeClaim\nmetadata:\n  name: postgres-pvc\n  namespace: ehs-system\nspec:\n  accessModes: ["ReadWriteOnce"]\n  resources:\n    requests:\n      storage: 20Gi` },
    ]},
    { name: 'services/', type: 'dir', children: [
      { name: 'postgres-statefulset.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: StatefulSet\nmetadata:\n  name: postgres\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: postgres\n        image: postgres:16-alpine\n        resources:\n          requests: { cpu: "200m", memory: "512Mi" }` },
      { name: 'redis-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: redis\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: redis\n        image: redis:7-alpine\n        resources:\n          requests: { cpu: "50m", memory: "64Mi" }` },
      { name: 'es-statefulset.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: StatefulSet\nmetadata:\n  name: elasticsearch\nspec:\n  serviceName: "elasticsearch"\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: elasticsearch\n        image: docker.elastic.co/elasticsearch/elasticsearch:8.12.0` },
      { name: 'milvus-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: milvus\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: milvus\n        image: milvusdb/milvus:v2.4.5\n        resources:\n          requests: { cpu: "500m", memory: "4Gi" }` },
      { name: 'neo4j-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: neo4j\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: neo4j\n        image: neo4j:5.16.0\n        env:\n        - name: NEO4J_ACCEPT_LICENSE_AGREEMENT\n          value: "yes"` },
      { name: 'java-backend-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: java-backend\nspec:\n  replicas: 2\n  strategy:\n    rollingUpdate:\n      maxSurge: 1\n      maxUnavailable: 0\n  template:\n    spec:\n      containers:\n      - name: ehs-backend\n        image: registry/ehs-backend:latest` },
      { name: 'ai-service-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: ai-service\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: ai-service\n        image: registry/ai-service:latest\n        resources:\n          requests:\n            nvidia.com/gpu: "1"` },
      { name: 'frontend-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: frontend\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: ehs-frontend\n        image: registry/ehs-frontend:latest\n        ports:\n        - containerPort: 80` },
    ]},
    { name: 'istio/', type: 'dir', children: [
      { name: 'gateway.yaml', type: 'file', content_preview: `apiVersion: networking.istio.io/v1beta1\nkind: Gateway\nmetadata:\n  name: ehs-gateway\n  namespace: ehs-system\nspec:\n  selector:\n    istio: ingressgateway\n  servers:\n  - port:\n      number: 80\n      name: http\n      protocol: HTTP\n    hosts:\n    - "ehs.example.com"` },
      { name: 'virtual-service.yaml', type: 'file', content_preview: `apiVersion: networking.istio.io/v1beta1\nkind: VirtualService\nmetadata:\n  name: ehs-routing\nspec:\n  hosts:\n  - "ehs.example.com"\n  http:\n  - match:\n    - uri:\n        prefix: /api\n    route:\n    - destination:\n        host: ehs-java-backend\n        port:\n          number: 8080` },
      { name: 'destination-rule.yaml', type: 'file', content_preview: `apiVersion: networking.istio.io/v1beta1\nkind: DestinationRule\nmetadata:\n  name: java-backend-dr\nspec:\n  host: ehs-java-backend\n  trafficPolicy:\n    connectionPool:\n      tcp:\n        maxConnections: 100\n    outlierDetection:\n      consecutive5xx: 5` },
      { name: 'sidecar.yaml', type: 'file', content_preview: `apiVersion: networking.istio.io/v1beta1\nkind: Sidecar\nmetadata:\n  name: default\n  namespace: ehs-system\nspec:\n  egress:\n  - hosts:\n    - "istio-system/*.default"\n    - "./*.infra"` },
    ]},
    { name: 'monitoring/', type: 'dir', children: [
      { name: 'prometheus.yaml', type: 'file', content_preview: `apiVersion: monitoring.coreos.com/v1\nkind: Prometheus\nmetadata:\n  name: ehs-prometheus\n  namespace: monitoring\nspec:\n  replicas: 1\n  retention: 30d\n  storage:\n    volumeClaimTemplate:\n      spec:\n        resources:\n          requests:\n            storage: 50Gi` },
      { name: 'grafana-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: grafana\n  namespace: monitoring\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: grafana\n        image: grafana/grafana:10.3.0\n        ports:\n        - containerPort: 3000` },
      { name: 'alert-rules.yaml', type: 'file', content_preview: `apiVersion: monitoring.coreos.com/v1\nkind: PrometheusRule\nmetadata:\n  name: ehs-alert-rules\nspec:\n  groups:\n  - name: ehs.rules\n    rules:\n    - alert: HighRagLatency\n      expr: histogram_quantile(0.99, rate(rag_latency_bucket[5m])) > 60` },
      { name: 'langfuse-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: langfuse\n  namespace: monitoring\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: langfuse\n        image: langfuse/langfuse:latest` },
      { name: 'mlflow-deployment.yaml', type: 'file', content_preview: `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: mlflow\n  namespace: monitoring\nspec:\n  replicas: 1\n  template:\n    spec:\n      containers:\n      - name: mlflow\n        image: ghcr.io/mlflow/mlflow:latest\n        resources:\n          requests: { cpu: "200m", memory: "256Mi" }` },
    ]},
  ]},
];
