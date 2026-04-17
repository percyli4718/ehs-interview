# EHS K8s + Istio + 监控 + LLMOps 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 EHS 项目补充 K8s 部署、Istio Service Mesh、Prometheus+Grafana 监控、LangFuse/MLflow 可观测性，使简历技术点有代码佐证。

**Architecture:** 基于 Kustomize 分层的 K8s 部署（base → istio → monitoring），Istio Gateway 替代 Nginx 作为入口，Prometheus 自动采集服务指标，LangFuse/MLflow 作为独立服务运行。

**Tech Stack:** K3s (K8s), Istio, Kustomize, Prometheus, Grafana, LangFuse, MLflow, Ragas, AgentEvals

---

### Task 1: K8s Base 基础设施（命名空间/配置/存储）

**Files:**
- Create: `infra/k8s/base/kustomization.yaml`
- Create: `infra/k8s/base/namespaces.yaml`
- Create: `infra/k8s/base/configmap.yaml`
- Create: `infra/k8s/base/secrets.yaml`
- Create: `infra/k8s/base/pvc.yaml`

- [ ] **Step 1: 创建 namespace 定义**

创建 `infra/k8s/base/namespaces.yaml`:
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: ehs-system
  labels:
    name: ehs-system
    istio-injection: enabled
```

- [ ] **Step 2: 创建 ConfigMap**

创建 `infra/k8s/base/configmap.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: ehs-config
  namespace: ehs-system
data:
  ES_URL: "http://ehs-elasticsearch.ehs-system.svc.cluster.local:9200"
  ES_INDEX: "ehs_documents"
  ES_TIMEOUT: "30"
  MILVUS_URI: "http://ehs-milvus.ehs-system.svc.cluster.local:19530"
  MILVUS_COLLECTION: "ehs_vectors"
  MILVUS_TIMEOUT: "30"
  NEO4J_URI: "bolt://ehs-neo4j.ehs-system.svc.cluster.local:7687"
  NEO4J_USER: "neo4j"
  NEO4J_DATABASE: "neo4j"
  NEO4J_PLUGIN: "apoc"
  POSTGRES_HOST: "ehs-postgres.ehs-system.svc.cluster.local"
  POSTGRES_PORT: "5432"
  POSTGRES_USER: "postgres"
  POSTGRES_DB: "ehs"
  REDIS_HOST: "ehs-redis.ehs-system.svc.cluster.local"
  REDIS_PORT: "6379"
  RAGAS_PASS_THRESHOLD: "0.7"
  RAGAS_MAX_CONTEXT: "5"
  SERVER_HOST: "0.0.0.0"
  SERVER_PORT: "8000"
  AI_SERVICE_URL: "http://ehs-ai-service.ehs-system.svc.cluster.local:8000"
  GRPC_AI_SERVICE_ADDRESS: "ehs-ai-service.ehs-system.svc.cluster.local:50051"
  # LangFuse
  LANGFUSE_URL: "http://ehs-langfuse.ehs-system.svc.cluster.local:3000"
  # MLflow
  MLFLOW_TRACKING_URI: "http://ehs-mlflow.ehs-system.svc.cluster.local:5000"
```

- [ ] **Step 3: 创建 Secrets**

创建 `infra/k8s/base/secrets.yaml`:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: ehs-secrets
  namespace: ehs-system
type: Opaque
stringData:
  NEO4J_PASSWORD: "ehs123456"
  POSTGRES_PASSWORD: "ehs123456"
  LANGFUSE_SALT: "ehs-salt-2026"
  LANGFUSE_ENCRYPTION_KEY: "0000000000000000000000000000000000000000000000000000000000000000"
  LANGFUSE_SECRET: "ehs-langfuse-secret-2026"
  MLFLOW_ARTIFACT_ROOT: "/mlruns"
```

- [ ] **Step 4: 创建 PVC（持久化存储）**

创建 `infra/k8s/base/pvc.yaml`:
```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: es-data-pvc
  namespace: ehs-system
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 10Gi
  storageClassName: local-path
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: milvus-data-pvc
  namespace: ehs-system
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 20Gi
  storageClassName: local-path
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: neo4j-data-pvc
  namespace: ehs-system
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 10Gi
  storageClassName: local-path
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: neo4j-logs-pvc
  namespace: ehs-system
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 5Gi
  storageClassName: local-path
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: pg-data-pvc
  namespace: ehs-system
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 10Gi
  storageClassName: local-path
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: redis-data-pvc
  namespace: ehs-system
spec:
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 2Gi
  storageClassName: local-path
```

- [ ] **Step 5: 创建 Kustomization 文件**

创建 `infra/k8s/base/kustomization.yaml`:
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ehs-system

resources:
  - namespaces.yaml
  - configmap.yaml
  - secrets.yaml
  - pvc.yaml

commonLabels:
  app.kubernetes.io/part-of: ehs-intelligent-security
  app.kubernetes.io/managed-by: kustomize
```

- [ ] **Step 6: Commit**

```bash
git add infra/k8s/base/
git commit -m "feat(k8s): add base infrastructure (namespace, configmap, secrets, pvc)"
```

---

### Task 2: K8s Service Manifests（8 个服务定义）

**Files:**
- Create: `infra/k8s/services/postgres-statefulset.yaml`
- Create: `infra/k8s/services/redis-deployment.yaml`
- Create: `infra/k8s/services/es-statefulset.yaml`
- Create: `infra/k8s/services/milvus-deployment.yaml`
- Create: `infra/k8s/services/neo4j-deployment.yaml`
- Create: `infra/k8s/services/java-backend-deployment.yaml`
- Create: `infra/k8s/services/ai-service-deployment.yaml`
- Create: `infra/k8s/services/frontend-deployment.yaml`
- Create: `infra/k8s/services/kustomization.yaml`

- [ ] **Step 1: PostgreSQL StatefulSet**

创建 `infra/k8s/services/postgres-statefulset.yaml`:
```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: ehs-postgres
  namespace: ehs-system
  labels:
    app: ehs-postgres
    component: database
spec:
  serviceName: ehs-postgres
  replicas: 1
  selector:
    matchLabels:
      app: ehs-postgres
  template:
    metadata:
      labels:
        app: ehs-postgres
        component: database
    spec:
      containers:
        - name: postgres
          image: postgres:15
          ports:
            - containerPort: 5432
              name: postgres
          env:
            - name: POSTGRES_USER
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: POSTGRES_USER
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: ehs-secrets
                  key: POSTGRES_PASSWORD
            - name: POSTGRES_DB
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: POSTGRES_DB
          resources:
            requests:
              cpu: 200m
              memory: 512Mi
            limits:
              cpu: 500m
              memory: 1Gi
          livenessProbe:
            exec:
              command: ["pg_isready", "-U", "postgres"]
            initialDelaySeconds: 30
            periodSeconds: 30
          readinessProbe:
            exec:
              command: ["pg_isready", "-U", "postgres"]
            initialDelaySeconds: 10
            periodSeconds: 10
          volumeMounts:
            - name: pg-data
              mountPath: /var/lib/postgresql/data
      volumes:
        - name: pg-data
          persistentVolumeClaim:
            claimName: pg-data-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-postgres
  namespace: ehs-system
spec:
  selector:
    app: ehs-postgres
  ports:
    - port: 5432
      targetPort: 5432
      name: postgres
  clusterIP: None
```

- [ ] **Step 2: Redis Deployment**

创建 `infra/k8s/services/redis-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-redis
  namespace: ehs-system
  labels:
    app: ehs-redis
    component: cache
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-redis
  template:
    metadata:
      labels:
        app: ehs-redis
        component: cache
    spec:
      containers:
        - name: redis
          image: redis:7-alpine
          ports:
            - containerPort: 6379
              name: redis
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              cpu: 200m
              memory: 256Mi
          livenessProbe:
            exec:
              command: ["redis-cli", "ping"]
            initialDelaySeconds: 10
            periodSeconds: 30
          readinessProbe:
            exec:
              command: ["redis-cli", "ping"]
            initialDelaySeconds: 5
            periodSeconds: 10
          volumeMounts:
            - name: redis-data
              mountPath: /data
      volumes:
        - name: redis-data
          persistentVolumeClaim:
            claimName: redis-data-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-redis
  namespace: ehs-system
spec:
  selector:
    app: ehs-redis
  ports:
    - port: 6379
      targetPort: 6379
      name: redis
```

- [ ] **Step 3: Elasticsearch StatefulSet**

创建 `infra/k8s/services/es-statefulset.yaml`:
```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: ehs-elasticsearch
  namespace: ehs-system
  labels:
    app: ehs-elasticsearch
    component: search
spec:
  serviceName: ehs-elasticsearch
  replicas: 1
  selector:
    matchLabels:
      app: ehs-elasticsearch
  template:
    metadata:
      labels:
        app: ehs-elasticsearch
        component: search
    spec:
      containers:
        - name: elasticsearch
          image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
          ports:
            - containerPort: 9200
              name: http
            - containerPort: 9300
              name: transport
          env:
            - name: discovery.type
              value: single-node
            - name: xpack.security.enabled
              value: "false"
            - name: ES_JAVA_OPTS
              value: "-Xms512m -Xmx512m"
          resources:
            requests:
              cpu: 500m
              memory: 1Gi
            limits:
              cpu: 1000m
              memory: 2Gi
          livenessProbe:
            httpGet:
              path: /_cluster/health
              port: 9200
            initialDelaySeconds: 60
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /_cluster/health
              port: 9200
            initialDelaySeconds: 30
            periodSeconds: 10
          volumeMounts:
            - name: es-data
              mountPath: /usr/share/elasticsearch/data
      volumes:
        - name: es-data
          persistentVolumeClaim:
            claimName: es-data-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-elasticsearch
  namespace: ehs-system
spec:
  selector:
    app: ehs-elasticsearch
  ports:
    - port: 9200
      targetPort: 9200
      name: http
    - port: 9300
      targetPort: 9300
      name: transport
  clusterIP: None
```

- [ ] **Step 4: Milvus Deployment**

创建 `infra/k8s/services/milvus-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-milvus
  namespace: ehs-system
  labels:
    app: ehs-milvus
    component: vector-db
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-milvus
  template:
    metadata:
      labels:
        app: ehs-milvus
        component: vector-db
    spec:
      containers:
        - name: milvus
          image: milvusdb/milvus:v2.3.0
          command: ["milvus", "run", "standalone"]
          ports:
            - containerPort: 19530
              name: grpc
            - containerPort: 9091
              name: metrics
          env:
            - name: ETCD_ENDPOINTS
              value: "ehs-etcd.ehs-system.svc.cluster.local:2379"
            - name: MINIO_ADDRESS
              value: "ehs-minio.ehs-system.svc.cluster.local:9000"
          resources:
            requests:
              cpu: 500m
              memory: 2Gi
            limits:
              cpu: 1000m
              memory: 4Gi
          livenessProbe:
            httpGet:
              path: /healthz
              port: 9091
            initialDelaySeconds: 90
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /healthz
              port: 9091
            initialDelaySeconds: 60
            periodSeconds: 10
          volumeMounts:
            - name: milvus-data
              mountPath: /var/lib/milvus
      volumes:
        - name: milvus-data
          persistentVolumeClaim:
            claimName: milvus-data-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-milvus
  namespace: ehs-system
spec:
  selector:
    app: ehs-milvus
  ports:
    - port: 19530
      targetPort: 19530
      name: grpc
    - port: 9091
      targetPort: 9091
      name: metrics
```

Note: etcd and minio are also needed as Milvus dependencies. For simplicity, they are included in the same file:

```yaml
# etcd for Milvus
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-etcd
  namespace: ehs-system
  labels:
    app: ehs-etcd
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-etcd
  template:
    metadata:
      labels:
        app: ehs-etcd
    spec:
      containers:
        - name: etcd
          image: quay.io/coreos/etcd:v3.5.10
          command:
            - etcd
            - "-advertise-client-urls=http://127.0.0.1:2379"
            - "-listen-client-urls=http://0.0.0.0:2379"
            - "--data-dir=/etcd"
            - "--auto-compaction-mode=revision"
            - "--auto-compaction-retention=1000"
          ports:
            - containerPort: 2379
              name: client
          resources:
            requests:
              cpu: 100m
              memory: 256Mi
            limits:
              cpu: 500m
              memory: 512Mi
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-etcd
  namespace: ehs-system
spec:
  selector:
    app: ehs-etcd
  ports:
    - port: 2379
      targetPort: 2379
      name: client
---
# MinIO for Milvus
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-minio
  namespace: ehs-system
  labels:
    app: ehs-minio
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-minio
  template:
    metadata:
      labels:
        app: ehs-minio
    spec:
      containers:
        - name: minio
          image: minio/minio:RELEASE.2023-12-20T01-00-02Z
          command: ["minio", "server", "/minio_data", "--console-address", ":9001"]
          ports:
            - containerPort: 9000
              name: api
            - containerPort: 9001
              name: console
          env:
            - name: MINIO_ROOT_USER
              value: minioadmin
            - name: MINIO_ROOT_PASSWORD
              value: minioadmin
          resources:
            requests:
              cpu: 100m
              memory: 256Mi
            limits:
              cpu: 500m
              memory: 512Mi
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-minio
  namespace: ehs-system
spec:
  selector:
    app: ehs-minio
  ports:
    - port: 9000
      targetPort: 9000
      name: api
    - port: 9001
      targetPort: 9001
      name: console
```

- [ ] **Step 5: Neo4j Deployment**

创建 `infra/k8s/services/neo4j-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-neo4j
  namespace: ehs-system
  labels:
    app: ehs-neo4j
    component: graph-db
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-neo4j
  template:
    metadata:
      labels:
        app: ehs-neo4j
        component: graph-db
    spec:
      containers:
        - name: neo4j
          image: neo4j:5.14
          ports:
            - containerPort: 7687
              name: bolt
            - containerPort: 7474
              name: browser
          env:
            - name: NEO4J_AUTH
              valueFrom:
                secretKeyRef:
                  name: ehs-secrets
                  key: NEO4J_PASSWORD
                # NEO4J_AUTH format: user/password
            - name: NEO4J_dbms_security_auth__enabled
              value: "true"
            - name: NEO4J_PLUGINS
              value: '["apoc"]'
            - name: LANG
              value: C.UTF-8
            - name: LC_ALL
              value: C.UTF-8
          resources:
            requests:
              cpu: 200m
              memory: 1Gi
            limits:
              cpu: 1000m
              memory: 2Gi
          livenessProbe:
            httpGet:
              path: /
              port: 7474
            initialDelaySeconds: 60
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /
              port: 7474
            initialDelaySeconds: 30
            periodSeconds: 10
          volumeMounts:
            - name: neo4j-data
              mountPath: /data
            - name: neo4j-logs
              mountPath: /logs
      volumes:
        - name: neo4j-data
          persistentVolumeClaim:
            claimName: neo4j-data-pvc
        - name: neo4j-logs
          persistentVolumeClaim:
            claimName: neo4j-logs-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-neo4j
  namespace: ehs-system
spec:
  selector:
    app: ehs-neo4j
  ports:
    - port: 7687
      targetPort: 7687
      name: bolt
    - port: 7474
      targetPort: 7474
      name: browser
```

- [ ] **Step 6: Java Backend Deployment（2 replicas + HPA）**

创建 `infra/k8s/services/java-backend-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-java-backend
  namespace: ehs-system
  labels:
    app: ehs-java-backend
    component: api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: ehs-java-backend
  template:
    metadata:
      labels:
        app: ehs-java-backend
        component: api
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8080"
        prometheus.io/path: "/actuator/prometheus"
    spec:
      containers:
        - name: java-backend
          image: ehs-java-backend:latest
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 8080
              name: http
          env:
            - name: AI_SERVICE_URL
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: AI_SERVICE_URL
            - name: GRPC_AI_SERVICE_ADDRESS
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: GRPC_AI_SERVICE_ADDRESS
          resources:
            requests:
              cpu: 1000m
              memory: 1Gi
            limits:
              cpu: 2000m
              memory: 2Gi
          livenessProbe:
            httpGet:
              path: /actuator/health/liveness
              port: 8080
            initialDelaySeconds: 120
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /actuator/health/readiness
              port: 8080
            initialDelaySeconds: 60
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-java-backend
  namespace: ehs-system
spec:
  selector:
    app: ehs-java-backend
  ports:
    - port: 8080
      targetPort: 8080
      name: http
---
# HPA for Java Backend
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: ehs-java-backend-hpa
  namespace: ehs-system
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ehs-java-backend
  minReplicas: 2
  maxReplicas: 5
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
```

- [ ] **Step 7: AI Service Deployment**

创建 `infra/k8s/services/ai-service-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-ai-service
  namespace: ehs-system
  labels:
    app: ehs-ai-service
    component: ai
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-ai-service
  template:
    metadata:
      labels:
        app: ehs-ai-service
        component: ai
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
    spec:
      containers:
        - name: ai-service
          image: ehs-ai-service:latest
          imagePullPolicy: IfNotPresent
          command: ["python", "-m", "uvicorn", "ai_service.server:app", "--host", "0.0.0.0", "--port", "8000"]
          ports:
            - containerPort: 8000
              name: http
            - containerPort: 50051
              name: grpc
          env:
            - name: ES_URL
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: ES_URL
            - name: ES_INDEX
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: ES_INDEX
            - name: ES_TIMEOUT
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: ES_TIMEOUT
            - name: MILVUS_URI
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: MILVUS_URI
            - name: MILVUS_COLLECTION
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: MILVUS_COLLECTION
            - name: MILVUS_TIMEOUT
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: MILVUS_TIMEOUT
            - name: NEO4J_URI
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: NEO4J_URI
            - name: NEO4J_USER
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: NEO4J_USER
            - name: NEO4J_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: ehs-secrets
                  key: NEO4J_PASSWORD
            - name: NEO4J_DATABASE
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: NEO4J_DATABASE
            - name: SERVER_HOST
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: SERVER_HOST
            - name: SERVER_PORT
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: SERVER_PORT
            - name: LANGFUSE_URL
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: LANGFUSE_URL
            - name: MLFLOW_TRACKING_URI
              valueFrom:
                configMapKeyRef:
                  name: ehs-config
                  key: MLFLOW_TRACKING_URI
          resources:
            requests:
              cpu: 500m
              memory: 2Gi
            limits:
              cpu: 1500m
              memory: 4Gi
          livenessProbe:
            httpGet:
              path: /
              port: 8000
            initialDelaySeconds: 30
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /ready
              port: 8000
            initialDelaySeconds: 15
            periodSeconds: 10
          volumeMounts:
            - name: models
              mountPath: /models
      volumes:
        - name: models
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-ai-service
  namespace: ehs-system
spec:
  selector:
    app: ehs-ai-service
  ports:
    - port: 8000
      targetPort: 8000
      name: http
    - port: 50051
      targetPort: 50051
      name: grpc
```

- [ ] **Step 8: Frontend Deployment**

创建 `infra/k8s/services/frontend-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-frontend
  namespace: ehs-system
  labels:
    app: ehs-frontend
    component: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-frontend
  template:
    metadata:
      labels:
        app: ehs-frontend
        component: web
    spec:
      containers:
        - name: frontend
          image: ehs-frontend:latest
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 80
              name: http
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              cpu: 200m
              memory: 128Mi
          livenessProbe:
            httpGet:
              path: /
              port: 80
            initialDelaySeconds: 10
            periodSeconds: 30
          readinessProbe:
            httpGet:
              path: /
              port: 80
            initialDelaySeconds: 5
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-frontend
  namespace: ehs-system
spec:
  selector:
    app: ehs-frontend
  ports:
    - port: 80
      targetPort: 80
      name: http
```

- [ ] **Step 9: Services Kustomization**

创建 `infra/k8s/services/kustomization.yaml`:
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ehs-system

resources:
  - ../base
  - postgres-statefulset.yaml
  - redis-deployment.yaml
  - es-statefulset.yaml
  - milvus-deployment.yaml
  - neo4j-deployment.yaml
  - java-backend-deployment.yaml
  - ai-service-deployment.yaml
  - frontend-deployment.yaml
```

- [ ] **Step 10: Commit**

```bash
git add infra/k8s/services/
git commit -m "feat(k8s): add all service manifests (postgres, redis, es, milvus, neo4j, java, ai, frontend)"
```

---

### Task 3: Istio Service Mesh 配置

**Files:**
- Create: `infra/k8s/istio/gateway.yaml`
- Create: `infra/k8s/istio/virtual-service.yaml`
- Create: `infra/k8s/istio/destination-rule.yaml`
- Create: `infra/k8s/istio/sidecar.yaml`
- Create: `infra/k8s/istio/kustomization.yaml`

- [ ] **Step 1: Istio Gateway**

创建 `infra/k8s/istio/gateway.yaml`:
```yaml
apiVersion: networking.istio.io/v1beta1
kind: Gateway
metadata:
  name: ehs-gateway
  namespace: ehs-system
spec:
  selector:
    istio: ingressgateway
  servers:
    - port:
        number: 80
        name: http
        protocol: HTTP
      hosts:
        - "ehs.local"
        - "localhost"
```

- [ ] **Step 2: VirtualService 路由**

创建 `infra/k8s/istio/virtual-service.yaml`:
```yaml
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: ehs-routing
  namespace: ehs-system
spec:
  hosts:
    - "ehs.local"
    - "localhost"
  gateways:
    - ehs-gateway
  http:
    # API 请求路由到 Java Backend
    - match:
        - uri:
            prefix: /api/
      route:
        - destination:
            host: ehs-java-backend.ehs-system.svc.cluster.local
            port:
              number: 8080
      timeout: 60s
      retries:
        attempts: 3
        perTryTimeout: 20s
        retryOn: 5xx,reset,connect-failure
    # 根路径到前端
    - route:
        - destination:
            host: ehs-frontend.ehs-system.svc.cluster.local
            port:
              number: 80
```

- [ ] **Step 3: DestinationRule（连接池 + 熔断 + 异常检测）**

创建 `infra/k8s/istio/destination-rule.yaml`:
```yaml
# Java Backend - 连接池 + 异常检测（解决首次调用超时问题）
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: ehs-java-backend
  namespace: ehs-system
spec:
  host: ehs-java-backend.ehs-system.svc.cluster.local
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 100
      http:
        h2UpgradePolicy: DO_NOT_UPGRADE
        http1MaxPendingRequests: 100
        http2MaxRequests: 1000
    outlierDetection:
      consecutive5xxErrors: 5
      interval: 30s
      baseEjectionTime: 30s
      maxEjectionPercent: 50
---
# AI Service - 限制连接池 + 较长超时
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: ehs-ai-service
  namespace: ehs-system
spec:
  host: ehs-ai-service.ehs-system.svc.cluster.local
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 50
      http:
        http1MaxPendingRequests: 50
        http2MaxRequests: 500
    outlierDetection:
      consecutive5xxErrors: 3
      interval: 15s
      baseEjectionTime: 60s
      maxEjectionPercent: 30
---
# Frontend
apiVersion: networking.istio.io/v1beta1
kind: DestinationRule
metadata:
  name: ehs-frontend
  namespace: ehs-system
spec:
  host: ehs-frontend.ehs-system.svc.cluster.local
  trafficPolicy:
    connectionPool:
      tcp:
        maxConnections: 1000
      http:
        http2MaxRequests: 10000
```

- [ ] **Step 4: Sidecar 策略（限制监听范围）**

创建 `infra/k8s/istio/sidecar.yaml`:
```yaml
apiVersion: networking.istio.io/v1beta1
kind: Sidecar
metadata:
  name: default-sidecar
  namespace: ehs-system
spec:
  workloadSelector:
    labels:
      component: api
  egress:
    - hosts:
        - "./ehs-ai-service"
        - "./ehs-java-backend"
        - "ehs-system/ehs-elasticsearch"
        - "ehs-system/ehs-milvus"
        - "ehs-system/ehs-neo4j"
        - "istio-system/*"
  ingress:
    - port:
        number: 8080
        protocol: HTTP
        name: http
```

- [ ] **Step 5: Istio Kustomization**

创建 `infra/k8s/istio/kustomization.yaml`:
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ehs-system

resources:
  - ../services
  - gateway.yaml
  - virtual-service.yaml
  - destination-rule.yaml
  - sidecar.yaml
```

- [ ] **Step 6: Commit**

```bash
git add infra/k8s/istio/
git commit -m "feat(istio): add gateway, virtual-service, destination-rule, sidecar config"
```

---

### Task 4: Prometheus + Grafana 监控

**Files:**
- Create: `infra/k8s/monitoring/kustomization.yaml`
- Create: `infra/k8s/monitoring/prometheus.yaml`
- Create: `infra/k8s/monitoring/grafana-deployment.yaml`
- Create: `infra/k8s/monitoring/service-monitors.yaml`
- Create: `infra/k8s/monitoring/alert-rules.yaml`
- Create: `infra/k8s/monitoring/dashboards/README.md`

- [ ] **Step 1: Prometheus Deployment**

创建 `infra/k8s/monitoring/prometheus.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: ehs-system
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s

    scrape_configs:
      - job_name: "prometheus"
        static_configs:
          - targets: ["localhost:9090"]

      - job_name: "java-backend"
        metrics_path: "/actuator/prometheus"
        static_configs:
          - targets: ["ehs-java-backend:8080"]
            labels:
              service: "java-backend"

      - job_name: "ai-service"
        metrics_path: "/metrics"
        static_configs:
          - targets: ["ehs-ai-service:8000"]
            labels:
              service: "ai-service"

      - job_name: "elasticsearch"
        static_configs:
          - targets: ["ehs-elasticsearch:9200"]

      - job_name: "milvus"
        metrics_path: "/metrics"
        static_configs:
          - targets: ["ehs-milvus:9091"]
            labels:
              service: "milvus"

      - job_name: "neo4j"
        static_configs:
          - targets: ["ehs-neo4j:7474"]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-prometheus
  namespace: ehs-system
  labels:
    app: ehs-prometheus
    component: monitoring
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-prometheus
  template:
    metadata:
      labels:
        app: ehs-prometheus
        component: monitoring
    spec:
      containers:
        - name: prometheus
          image: prom/prometheus:v2.48.0
          args:
            - "--config.file=/etc/prometheus/prometheus.yml"
            - "--storage.tsdb.path=/prometheus"
            - "--storage.tsdb.retention.time=7d"
          ports:
            - containerPort: 9090
              name: http
          resources:
            requests:
              cpu: 200m
              memory: 512Mi
            limits:
              cpu: 500m
              memory: 1Gi
          volumeMounts:
            - name: config
              mountPath: /etc/prometheus
            - name: data
              mountPath: /prometheus
      volumes:
        - name: config
          configMap:
            name: prometheus-config
        - name: data
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-prometheus
  namespace: ehs-system
spec:
  selector:
    app: ehs-prometheus
  ports:
    - port: 9090
      targetPort: 9090
      name: http
```

- [ ] **Step 2: Grafana Deployment**

创建 `infra/k8s/monitoring/grafana-deployment.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: grafana-datasources
  namespace: ehs-system
data:
  datasources.yaml: |
    apiVersion: 1
    datasources:
      - name: Prometheus
        type: prometheus
        access: proxy
        url: http://ehs-prometheus:9090
        isDefault: true
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-grafana
  namespace: ehs-system
  labels:
    app: ehs-grafana
    component: monitoring
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-grafana
  template:
    metadata:
      labels:
        app: ehs-grafana
        component: monitoring
    spec:
      containers:
        - name: grafana
          image: grafana/grafana:10.2.0
          ports:
            - containerPort: 3000
              name: http
          env:
            - name: GF_SECURITY_ADMIN_USER
              value: "admin"
            - name: GF_SECURITY_ADMIN_PASSWORD
              value: "ehs123456"
            - name: GF_USERS_ALLOW_SIGN_UP
              value: "false"
          resources:
            requests:
              cpu: 100m
              memory: 256Mi
            limits:
              cpu: 500m
              memory: 512Mi
          volumeMounts:
            - name: datasources
              mountPath: /etc/grafana/provisioning/datasources
      volumes:
        - name: datasources
          configMap:
            name: grafana-datasources
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-grafana
  namespace: ehs-system
spec:
  selector:
    app: ehs-grafana
  ports:
    - port: 3000
      targetPort: 3000
      name: http
```

- [ ] **Step 3: Alert Rules**

创建 `infra/k8s/monitoring/alert-rules.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-alerts
  namespace: ehs-system
data:
  alerts.yml: |
    groups:
      - name: ehs-alerts
        rules:
          # Java Pod 重启频繁
          - alert: JavaPodFrequentRestarts
            expr: increase(kube_pod_container_status_restarts_total{namespace="ehs-system",container="java-backend"}[5m]) > 3
            for: 5m
            labels:
              severity: warning
            annotations:
              summary: "Java Pod 频繁重启（{{ $value }} 次/5分钟）"
              description: "疑似 OOM，请检查内存使用"

          # RAG 检索延迟过高
          - alert: HighRagLatency
            expr: histogram_quantile(0.99, rate(ai_rag_latency_seconds_bucket[5m])) > 60
            for: 5m
            labels:
              severity: warning
            annotations:
              summary: "RAG 检索 P99 延迟 {{ $value }}s"
              description: "向量库/ES 性能瓶颈"

          # 5xx 错误率过高
          - alert: High5xxErrorRate
            expr: rate(http_requests_total{status=~"5..",namespace="ehs-system"}[5m]) / rate(http_requests_total{namespace="ehs-system"}[5m]) > 0.05
            for: 2m
            labels:
              severity: critical
            annotations:
              summary: "5xx 错误率 {{ $value | humanizePercentage }}"
              description: "服务间通信异常"

          # LLM 幻觉检测（通过 Ragas 评分）
          - alert: LLMFaithfulnessLow
            expr: ragas_faithfulness_score < 0.7
            for: 5m
            labels:
              severity: warning
            annotations:
              summary: "LLM 忠实度评分 {{ $value }}"
              description: "答案可能包含上下文中不存在的信息（幻觉）"
```

Note: 将 alert-rules 挂载到 Prometheus 需要更新 prometheus.yaml 的 ConfigMap 中加上 alert rules 配置。修改 prometheus-config 的 prometheus.yml 添加 `rule_files` 段：

```yaml
# 在 prometheus.yml 的 global 段后添加
    rule_files:
      - /etc/prometheus/alerts/*.yml
```

并在 Prometheus Deployment 的 volumeMounts 中添加：

```yaml
            - name: alerts
              mountPath: /etc/prometheus/alerts
```

并在 volumes 中添加：

```yaml
        - name: alerts
          configMap:
            name: prometheus-alerts
```

- [ ] **Step 4: Service Monitors**

创建 `infra/k8s/monitoring/service-monitors.yaml`:
```yaml
# Note: ServiceMonitor 需要 Prometheus Operator CRD
# 如果使用独立 Prometheus，通过 ConfigMap 配置（已在 Step 1 中实现）
# 此文件保留为文档，说明如何在使用 Prometheus Operator 时配置

# 当使用 Prometheus Operator 时，取消注释以下配置：
# apiVersion: monitoring.coreos.com/v1
# kind: ServiceMonitor
# metadata:
#   name: ehs-java-backend-monitor
#   namespace: ehs-system
# spec:
#   selector:
#     matchLabels:
#       app: ehs-java-backend
#   endpoints:
#     - port: http
#       path: /actuator/prometheus
#       interval: 15s
---
# Python AI Service 健康检查指标
apiVersion: v1
kind: ConfigMap
metadata:
  name: ai-service-metrics
  namespace: ehs-system
data:
  # Python 代码中添加 /metrics 端点
  metrics_endpoint.py: |
    """在 ai_service/server.py 中添加 Prometheus 指标"""
    from prometheus_client import Histogram, Counter, generate_latest, CONTENT_TYPE_LATEST
    from fastapi import Response
    import time

    # 指标定义
    RAG_LATENCY = Histogram('ai_rag_latency_seconds', 'RAG 检索延迟（秒）', labelnames=['source'])
    RAG_REQUESTS = Counter('ai_rag_requests_total', 'RAG 请求总数', labelnames=['source', 'status'])
    AGENT_WORKFLOW_LATENCY = Histogram('ai_agent_workflow_latency_seconds', 'Agent 工作流延迟', labelnames=['workflow_type'])
    LLM_CALLS = Counter('ai_llm_calls_total', 'LLM 调用次数', labelnames=['model'])

    @app.get("/metrics")
    async def metrics():
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

- [ ] **Step 5: 在 Python AI Service 中添加 Prometheus 指标端点**

在 `python/ai_service/server.py` 的 imports 中添加 Prometheus 指标（在 lifespan 函数之前）：

```python
from prometheus_client import Histogram, Counter, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response
import time

# Prometheus 指标定义
RAG_LATENCY = Histogram('ai_rag_latency_seconds', 'RAG retrieval latency in seconds', labelnames=['source'])
RAG_REQUESTS = Counter('ai_rag_requests_total', 'Total RAG requests count', labelnames=['source', 'status'])
AGENT_WORKFLOW_LATENCY = Histogram('ai_agent_workflow_latency_seconds', 'Agent workflow latency', labelnames=['workflow_type'])
AGENT_DECISIONS = Counter('ai_agent_decisions_total', 'Agent decisions count', labelnames=['type', 'status'])
LLM_CALLS = Counter('ai_llm_calls_total', 'LLM API call count', labelnames=['model'])
LLM_TOKEN_USAGE = Counter('ai_llm_tokens_total', 'LLM token usage', labelnames=['model', 'type'])
```

在 `rag_retrieve` 函数内部添加指标记录（在 `service.retrieve` 调用前后）：

```python
# 在 rag_retrieve 函数中，start_time 记录后添加：
source_label = ",".join(request.sources) if hasattr(request, 'sources') else "all"

# 在 rag_retrieve 函数 return 前添加：
latency_s = latency_ms / 1000.0
RAG_LATENCY.labels(source=source_label).observe(latency_s)
status = "success" if documents else "no_results"
RAG_REQUESTS.labels(source=source_label, status=status).inc()
```

在 `agent_decide` 函数中添加指标记录（在 workflow.invoke 调用后）：

```python
# 在 agent_decide 函数 workflow.invoke 调用后添加：
AGENT_WORKFLOW_LATENCY.labels(workflow_type="four_level").observe(
    (datetime.now() - start_time).total_seconds()
)
```

在 `server.py` 末尾添加 `/metrics` 端点：

```python
@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
```

- [ ] **Step 6: 添加 prometheus_client 依赖**

在 `python/requirements.txt` 中添加：
```
prometheus-client>=0.19.0
```

- [ ] **Step 7: Monitoring Kustomization**

创建 `infra/k8s/monitoring/kustomization.yaml`:
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ehs-system

resources:
  - ../istio
  - prometheus.yaml
  - grafana-deployment.yaml
  - alert-rules.yaml
  - service-monitors.yaml
```

- [ ] **Step 8: Commit**

```bash
git add infra/k8s/monitoring/ python/ai_service/server.py python/requirements.txt
git commit -m "feat(monitoring): add prometheus, grafana, alert rules, and prometheus metrics"
```

---

### Task 5: LangFuse 可观测性

**Files:**
- Modify: `docker-compose.yml:152-166` (取消注释 LangFuse 服务)
- Create: `infra/k8s/monitoring/langfuse-deployment.yaml`
- Modify: `python/ai_service/server.py` (添加 LangFuse 追踪)
- Modify: `python/requirements.txt` (添加 langfuse 依赖)
- Modify: `python/ai_service/config.py` (添加 LangFuse 配置)

- [ ] **Step 1: 启用 docker-compose.yml 中的 LangFuse**

修改 `docker-compose.yml`，将 LangFuse 服务从注释改为启用：

```yaml
  # ============ 可观测性 ============

  # LangFuse (LLMOps Trace)
  langfuse:
    image: langfuse/langfuse:latest
    container_name: ehs-langfuse
    ports:
      - "3001:3000"
    environment:
      - DATABASE_URL=postgresql://postgres:ehs123456@postgres:5432/langfuse
      - SALT=mysalt
      - ENCRYPTION_KEY=0000000000000000000000000000000000000000000000000000000000000000
      - NEXTAUTH_URL=http://localhost:3001
      - SECRET=mysecret
    depends_on:
      postgres:
        condition: service_healthy
```

- [ ] **Step 2: LangFuse K8s Deployment**

创建 `infra/k8s/monitoring/langfuse-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-langfuse
  namespace: ehs-system
  labels:
    app: ehs-langfuse
    component: llmops
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-langfuse
  template:
    metadata:
      labels:
        app: ehs-langfuse
        component: llmops
    spec:
      containers:
        - name: langfuse
          image: langfuse/langfuse:latest
          ports:
            - containerPort: 3000
              name: http
          env:
            - name: DATABASE_URL
              value: "postgresql://postgres:ehs123456@ehs-postgres:5432/langfuse"
            - name: SALT
              valueFrom:
                secretKeyRef:
                  name: ehs-secrets
                  key: LANGFUSE_SALT
            - name: ENCRYPTION_KEY
              valueFrom:
                secretKeyRef:
                  name: ehs-secrets
                  key: LANGFUSE_ENCRYPTION_KEY
            - name: NEXTAUTH_URL
              value: "http://localhost:3001"
            - name: NEXTAUTH_SECRET
              valueFrom:
                secretKeyRef:
                  name: ehs-secrets
                  key: LANGFUSE_SECRET
          resources:
            requests:
              cpu: 200m
              memory: 512Mi
            limits:
              cpu: 500m
              memory: 1Gi
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-langfuse
  namespace: ehs-system
spec:
  selector:
    app: ehs-langfuse
  ports:
    - port: 3000
      targetPort: 3000
      name: http
```

- [ ] **Step 3: 添加 LangFuse 配置类**

在 `python/ai_service/config.py` 末尾添加（在 `server_config` 之前）：

```python
@dataclass
class LangFuseConfig:
    """LangFuse LLMOps 配置"""
    _url: str = field(default="", init=False)
    _public_key: str = field(default="", init=False)
    _secret_key: str = field(default="", init=False)
    _enabled: bool = field(default=False, init=False)

    def __post_init__(self):
        self._url = os.getenv("LANGFUSE_URL", "http://localhost:3001")
        self._public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "pk-lf-dev-1234567890")
        self._secret_key = os.getenv("LANGFUSE_SECRET_KEY", "sk-lf-dev-1234567890")
        self._enabled = os.getenv("LANGFUSE_ENABLED", "false").lower() == "true"

    @property
    def url(self) -> str:
        return self._url

    @property
    def public_key(self) -> str:
        return self._public_key

    @property
    def secret_key(self) -> str:
        return self._secret_key

    @property
    def enabled(self) -> bool:
        return self._enabled


def get_langfuse_config() -> LangFuseConfig:
    """获取 LangFuse 配置实例"""
    return LangFuseConfig()


langfuse_config = get_langfuse_config()
```

- [ ] **Step 4: 添加 LangFuse 依赖**

在 `python/requirements.txt` 中添加：
```
langfuse>=2.20.0
```

- [ ] **Step 5: 在 server.py 中集成 LangFuse 追踪**

在 `python/ai_service/server.py` 的 lifespan 函数中初始化 LangFuse：

```python
from langfuse import Langfuse

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    setup_logging(level="INFO", json_format=True)
    app.state.graph_rag_service = GraphRAGService()

    # 初始化 LangFuse
    from ai_service.config import langfuse_config
    if langfuse_config.enabled:
        app.state.langfuse = Langfuse(
            public_key=langfuse_config.public_key,
            secret_key=langfuse_config.secret_key,
            host=langfuse_config.url,
        )
        logger.info("LangFuse initialized")
    else:
        app.state.langfuse = None
        logger.info("LangFuse disabled (set LANGFUSE_ENABLED=true to enable)")

    yield

    # 关闭时清理
    await app.state.graph_rag_service.close()
    if app.state.langfuse:
        app.state.langfuse.flush()
        logger.info("LangFuse flushed")
```

在 `rag_retrieve` 函数中追踪 RAG 检索：

```python
@app.post("/api/rag/retrieve", response_model=RetrieveResponse)
async def rag_retrieve(request: RetrieveRequest):
    service: GraphRAGService = app.state.graph_rag_service

    # LangFuse trace
    trace = None
    if app.state.langfuse:
        trace = app.state.langfuse.trace(
            name="rag_retrieve",
            input={"query": request.query, "top_k": request.top_k, "sources": request.sources},
        )

    start_time = datetime.now()
    documents = await service.retrieve(request.query, request.top_k)
    latency_ms = (datetime.now() - start_time).total_seconds() * 1000

    # LangFuse update
    if trace:
        trace.update(
            output={"total": len(documents), "latency_ms": latency_ms},
            metadata={"sources_used": request.sources},
        )

    return {
        "documents": [
            {"id": doc.id, "content": doc.content, "score": doc.score, "source": doc.source}
            for doc in documents
        ],
        "latency_ms": latency_ms,
        "total": len(documents)
    }
```

- [ ] **Step 6: 在 Agent 决策中追踪**

在 `agent_decide` 函数中添加 LangFuse trace：

```python
@app.post("/api/agent/decide", response_model=DecisionResponse)
async def agent_decide(request: DecisionRequest):
    # LangFuse trace
    trace = None
    if app.state.langfuse:
        trace = app.state.langfuse.trace(
            name="agent_decision",
            input={
                "scenario_id": request.scenario_id,
                "incident_type": request.incident_type,
                "incident_level": request.incident_level,
            },
        )

    # ... existing initial_state code ...

    try:
        workflow = create_four_level_agent_workflow()
        result = workflow.invoke(initial_state)

        if trace:
            trace.update(
                output={"task_id": result["task_id"], "status": result.get("current_state")},
                metadata={
                    "incident_type": result["context"].get("incident_type"),
                    "incident_level": result["context"].get("incident_level"),
                },
            )

        return {
            # ... existing return code ...
        }
    except Exception as e:
        if trace:
            trace.update(
                output={"error": str(e)},
                level="ERROR",
            )
        raise HTTPException(status_code=500, detail=str(e))
```

- [ ] **Step 7: Commit**

```bash
git add docker-compose.yml infra/k8s/monitoring/langfuse-deployment.yaml python/ai_service/server.py python/ai_service/config.py python/requirements.txt
git commit -m "feat(langfuse): enable LangFuse LLMOps tracing in docker-compose, k8s, and python service"
```

---

### Task 6: MLflow LLM 实验管理

**Files:**
- Create: `infra/k8s/monitoring/mlflow-deployment.yaml`
- Create: `python/ai_service/evals/mlflow_tracker.py`
- Modify: `python/requirements.txt` (添加 mlflow 依赖)

- [ ] **Step 1: MLflow K8s Deployment**

创建 `infra/k8s/monitoring/mlflow-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ehs-mlflow
  namespace: ehs-system
  labels:
    app: ehs-mlflow
    component: mlops
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ehs-mlflow
  template:
    metadata:
      labels:
        app: ehs-mlflow
        component: mlops
    spec:
      containers:
        - name: mlflow
          image: ghcr.io/mlflow/mlflow:v2.8.0
          command:
            - mlflow
            - server
            - "--host=0.0.0.0"
            - "--port=5000"
            - "--backend-store-uri=sqlite:////mlflow/mlflow.db"
            - "--default-artifact-root=/mlflow/artifacts"
          ports:
            - containerPort: 5000
              name: http
          resources:
            requests:
              cpu: 200m
              memory: 512Mi
            limits:
              cpu: 500m
              memory: 1Gi
          volumeMounts:
            - name: mlflow-data
              mountPath: /mlflow
      volumes:
        - name: mlflow-data
          emptyDir: {}
---
apiVersion: v1
kind: Service
metadata:
  name: ehs-mlflow
  namespace: ehs-system
spec:
  selector:
    app: ehs-mlflow
  ports:
    - port: 5000
      targetPort: 5000
      name: http
```

- [ ] **Step 2: MLflow Tracker 模块**

创建 `python/ai_service/evals/mlflow_tracker.py`:
```python
"""MLflow LLM 实验追踪 - 记录 Ragas 评估结果和 Agent 决策指标。"""
from __future__ import annotations

import logging
import os
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# MLflow 懒加载（避免不需要时依赖安装）
_mlflow = None


def _get_mlflow():
    """延迟导入 MLflow"""
    global _mlflow
    if _mlflow is None:
        try:
            import mlflow
            _mlflow = mlflow
        except ImportError:
            logger.warning("MLflow not installed, tracking disabled")
            _mlflow = None
    return _mlflow


class MLflowTracker:
    """MLflow 实验追踪器。

    用于记录 RAG 评估指标和 Agent 决策质量到 MLflow，
    支持不同 Prompt/模型配置的实验对比。

    Example:
        >>> tracker = MLflowTracker()
        >>> tracker.log_rag_evaluation(faithfulness=0.85, recall=0.72)
    """

    def __init__(self, tracking_uri: Optional[str] = None):
        """初始化 MLflow Tracker。

        Args:
            tracking_uri: MLflow server URL，默认从环境变量 MLFLOW_TRACKING_URI 读取
        """
        mlflow = _get_mlflow()
        if mlflow is None:
            self._enabled = False
            return

        self._enabled = True
        uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
        mlflow.set_tracking_uri(uri)

    def log_rag_evaluation(
        self,
        faithfulness: float,
        recall: float,
        precision: float,
        answer_relevance: float,
        experiment_name: str = "rag_eval",
        run_name: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> None:
        """记录 RAG 评估结果到 MLflow。

        Args:
            faithfulness: 忠实度评分 (0-1)
            recall: 召回率 (0-1)
            precision: 精确度 (0-1)
            answer_relevance: 答案相关性 (0-1)
            experiment_name: 实验名称
            run_name: 运行名称（可选，用于对比不同配置）
            params: 实验参数（如 prompt_version, model 等）
        """
        if not self._enabled:
            return

        import mlflow

        mlflow.set_experiment(experiment_name)
        with mlflow.start_run(run_name=run_name):
            # 记录指标
            mlflow.log_metric("faithfulness", faithfulness)
            mlflow.log_metric("recall", recall)
            mlflow.log_metric("precision", precision)
            mlflow.log_metric("answer_relevance", answer_relevance)

            # 记录实验参数
            if params:
                mlflow.log_params(params)

            # 记录整体评分
            avg_score = (faithfulness + recall + precision + answer_relevance) / 4
            mlflow.log_metric("avg_score", avg_score)

            logger.info(
                f"MLflow RAG evaluation logged: faithfulness={faithfulness:.3f}, "
                f"recall={recall:.3f}, precision={precision:.3f}"
            )

    def log_agent_decision(
        self,
        task_id: str,
        incident_type: str,
        incident_level: str,
        tool_call_accuracy: float = 1.0,
        workflow_completeness: float = 1.0,
        experiment_name: str = "agent_eval",
        params: Optional[Dict[str, Any]] = None,
    ) -> None:
        """记录 Agent 决策指标到 MLflow。

        Args:
            task_id: 任务 ID
            incident_type: 事故类型
            incident_level: 事故等级
            tool_call_accuracy: 工具调用准确率 (0-1)
            workflow_completeness: 工作流完整度 (0-1)
            experiment_name: 实验名称
            params: 实验参数
        """
        if not self._enabled:
            return

        import mlflow

        mlflow.set_experiment(experiment_name)
        with mlflow.start_run(run_name=f"decision_{task_id}"):
            mlflow.log_metric("tool_call_accuracy", tool_call_accuracy)
            mlflow.log_metric("workflow_completeness", workflow_completeness)
            mlflow.log_param("incident_type", incident_type)
            mlflow.log_param("incident_level", incident_level)

            if params:
                mlflow.log_params(params)

            logger.info(
                f"MLflow agent decision logged: task_id={task_id}, "
                f"accuracy={tool_call_accuracy:.3f}"
            )
```

- [ ] **Step 3: 添加 MLflow 依赖**

在 `python/requirements.txt` 中添加：
```
mlflow>=2.8.0
```

- [ ] **Step 4: Commit**

```bash
git add infra/k8s/monitoring/mlflow-deployment.yaml python/ai_service/evals/mlflow_tracker.py python/requirements.txt
git commit -m "feat(mlflow): add MLflow LLM experiment tracking service and tracker module"
```

---

### Task 7: AgentEvals Agent 评估模块

**Files:**
- Create: `python/ai_service/evals/agent_evaluator.py`
- Create: `python/tests/evals/test_agent_evaluator.py`

- [ ] **Step 1: 编写测试**

创建 `python/tests/evals/test_agent_evaluator.py`:
```python
"""AgentEvals 评估器测试。"""
import pytest
from ai_service.evals.agent_evaluator import AgentEvaluator


class TestAgentEvaluator:
    """AgentEvaluator 测试。"""

    @pytest.fixture
    def evaluator(self):
        return AgentEvaluator(pass_threshold=0.7)

    def test_evaluate_tool_call_accuracy_perfect(self, evaluator):
        """工具调用全部正确应返回 1.0。"""
        expected_tools = ["risk_perception", "plan_retrieval", "path_planning", "resource_dispatch"]
        actual_tools = ["risk_perception", "plan_retrieval", "path_planning", "resource_dispatch"]
        result = evaluator.evaluate_tool_call_accuracy(expected_tools, actual_tools)
        assert result.score == 1.0
        assert result.passed is True

    def test_evaluate_tool_call_accuracy_partial(self, evaluator):
        """部分工具调用正确应返回部分分数。"""
        expected_tools = ["risk_perception", "plan_retrieval", "path_planning", "resource_dispatch"]
        actual_tools = ["risk_perception", "plan_retrieval", "path_planning"]
        result = evaluator.evaluate_tool_call_accuracy(expected_tools, actual_tools)
        assert result.score == pytest.approx(0.75)
        assert result.passed is True

    def test_evaluate_tool_call_accuracy_wrong(self, evaluator):
        """工具调用全部错误应返回 0.0。"""
        expected_tools = ["risk_perception", "plan_retrieval"]
        actual_tools = ["wrong_tool_1", "wrong_tool_2"]
        result = evaluator.evaluate_tool_call_accuracy(expected_tools, actual_tools)
        assert result.score == 0.0
        assert result.passed is False

    def test_evaluate_workflow_completeness_all_steps(self, evaluator):
        """所有步骤完成应返回 1.0。"""
        steps = [
            {"name": "risk_perception", "completed": True},
            {"name": "plan_retrieval", "completed": True},
            {"name": "path_planning", "completed": True},
            {"name": "resource_dispatch", "completed": True},
        ]
        result = evaluator.evaluate_workflow_completeness(steps)
        assert result.score == 1.0
        assert result.passed is True

    def test_evaluate_workflow_completeness_partial(self, evaluator):
        """部分步骤完成应返回部分分数。"""
        steps = [
            {"name": "risk_perception", "completed": True},
            {"name": "plan_retrieval", "completed": True},
            {"name": "path_planning", "completed": False},
            {"name": "resource_dispatch", "completed": False},
        ]
        result = evaluator.evaluate_workflow_completeness(steps)
        assert result.score == 0.5
        assert result.passed is False  # 0.5 < 0.7 threshold

    def test_evaluate_workflow_completeness_empty(self, evaluator):
        """空步骤列表应返回 0.0。"""
        result = evaluator.evaluate_workflow_completeness([])
        assert result.score == 0.0
        assert result.passed is False

    def test_evaluate_reflection_quality(self, evaluator):
        """自反思质量评估。"""
        messages = [
            "风险感知完成",
            "重新评估传感器数据",
            "修正事故类型判断",
            "预案检索完成",
        ]
        result = evaluator.evaluate_reflection_quality(messages)
        assert result.score > 0.0

    def test_evaluate_reflection_quality_no_reflection(self, evaluator):
        """无自反思消息应返回 0.0。"""
        messages = [
            "风险感知完成",
            "预案检索完成",
            "路径规划完成",
            "资源调度完成",
        ]
        result = evaluator.evaluate_reflection_quality(messages)
        assert result.score == 0.0

    def test_full_evaluation(self, evaluator):
        """完整评估流程。"""
        expected_tools = ["risk_perception", "plan_retrieval", "path_planning", "resource_dispatch"]
        actual_tools = ["risk_perception", "plan_retrieval", "path_planning", "resource_dispatch"]
        steps = [
            {"name": "risk_perception", "completed": True},
            {"name": "plan_retrieval", "completed": True},
            {"name": "path_planning", "completed": True},
            {"name": "resource_dispatch", "completed": True},
        ]
        messages = ["风险感知完成", "重新评估传感器数据", "修正事故类型判断"]

        result = evaluator.full_evaluation(expected_tools, actual_tools, steps, messages)
        assert result["tool_call_accuracy"] == 1.0
        assert result["workflow_completeness"] == 1.0
        assert result["reflection_quality"] > 0.0
        assert result["overall_passed"] is True
```

- [ ] **Step 2: 实现 AgentEvaluator**

创建 `python/ai_service/evals/agent_evaluator.py`:
```python
"""AgentEvals 评估器 - 四级 Agent 决策质量评估。"""
from __future__ import annotations

import logging
from typing import Dict, Any, List

from .metrics import EvalResult, MetricType

logger = logging.getLogger(__name__)

DEFAULT_AGENT_PASS_THRESHOLD: float = 0.7

# 四级 Agent 完整步骤
FOUR_LEVEL_AGENT_STEPS: List[str] = [
    "risk_perception",
    "plan_retrieval",
    "path_planning",
    "resource_dispatch",
]

# 自反思关键词
REFLECTION_KEYWORDS: List[str] = [
    "重新", "修正", "调整", "反思", "重新评估",
    "re-evaluate", "revise", "rethink", "adjust",
]


class AgentEvaluator:
    """四级 Agent 决策质量评估器。

    评估维度:
    - Tool Call Accuracy: 工具调用正确性
    - Workflow Completeness: 工作流完整度
    - Reflection Quality: 自反思质量

    Example:
        >>> evaluator = AgentEvaluator(pass_threshold=0.7)
        >>> result = evaluator.evaluate_tool_call_accuracy(expected, actual)
    """

    def __init__(self, pass_threshold: float = DEFAULT_AGENT_PASS_THRESHOLD):
        """初始化评估器。

        Args:
            pass_threshold: 通过阈值 (0-1)
        """
        if not 0 <= pass_threshold <= 1:
            raise ValueError(f"pass_threshold must be 0-1, got {pass_threshold}")
        self.pass_threshold = pass_threshold

    def evaluate_tool_call_accuracy(
        self,
        expected_tools: List[str],
        actual_tools: List[str],
    ) -> EvalResult:
        """评估工具调用准确率。

        Args:
            expected_tools: 预期调用的工具列表
            actual_tools: 实际调用的工具列表

        Returns:
            评估结果
        """
        if not expected_tools:
            return EvalResult(
                metric_name=MetricType.TOOL_CALL_ACCURACY.value,
                score=0.0,
                reason="Empty expected_tools",
            )

        correct_calls = sum(1 for t in actual_tools if t in expected_tools)
        score = correct_calls / len(expected_tools)
        passed = score >= self.pass_threshold

        return EvalResult(
            metric_name=MetricType.TOOL_CALL_ACCURACY.value,
            score=score,
            reason=f"{correct_calls}/{len(expected_tools)} tools called correctly",
            feedback=None if passed else "工具调用不完整，部分 Agent 未被执行",
        )

    def evaluate_workflow_completeness(
        self,
        steps: List[Dict[str, Any]],
    ) -> EvalResult:
        """评估工作流完整度。

        Args:
            steps: 步骤列表，每个步骤包含 {"name": str, "completed": bool}

        Returns:
            评估结果
        """
        if not steps:
            return EvalResult(
                metric_name=MetricType.WORKFLOW_COMPLETENESS.value,
                score=0.0,
                reason="Empty steps",
            )

        completed = sum(1 for s in steps if s.get("completed", False))
        score = completed / len(steps)
        passed = score >= self.pass_threshold

        missing = [s["name"] for s in steps if not s.get("completed", False)]
        return EvalResult(
            metric_name=MetricType.WORKFLOW_COMPLETENESS.value,
            score=score,
            reason=f"{completed}/{len(steps)} steps completed",
            feedback=f"缺失步骤: {', '.join(missing)}" if missing else None,
        )

    def evaluate_reflection_quality(
        self,
        messages: List[str],
    ) -> EvalResult:
        """评估自反思质量。

        通过检查消息中是否包含反思相关关键词来判断。

        Args:
            messages: Agent 消息列表

        Returns:
            评估结果
        """
        if not messages:
            return EvalResult(
                metric_name=MetricType.REFLECTION_QUALITY.value,
                score=0.0,
                reason="Empty messages",
            )

        reflection_count = 0
        for msg in messages:
            msg_lower = msg.lower()
            if any(kw in msg_lower for kw in REFLECTION_KEYWORDS):
                reflection_count += 1

        score = min(reflection_count / max(len(messages), 1), 1.0)
        passed = score >= self.pass_threshold

        return EvalResult(
            metric_name=MetricType.REFLECTION_QUALITY.value,
            score=score,
            reason=f"{reflection_count} reflection messages found",
            feedback=None if passed else "缺乏自反思机制，建议增加重新评估逻辑",
        )

    def full_evaluation(
        self,
        expected_tools: List[str],
        actual_tools: List[str],
        steps: List[Dict[str, Any]],
        messages: List[str],
    ) -> Dict[str, Any]:
        """完整 Agent 评估。

        Args:
            expected_tools: 预期工具列表
            actual_tools: 实际工具列表
            steps: 步骤列表
            messages: 消息列表

        Returns:
            包含所有维度的评估结果字典
        """
        accuracy = self.evaluate_tool_call_accuracy(expected_tools, actual_tools)
        completeness = self.evaluate_workflow_completeness(steps)
        reflection = self.evaluate_reflection_quality(messages)

        overall_passed = all([
            accuracy.score >= self.pass_threshold,
            completeness.score >= self.pass_threshold,
        ])

        return {
            "tool_call_accuracy": accuracy.score,
            "workflow_completeness": completeness.score,
            "reflection_quality": reflection.score,
            "overall_passed": overall_passed,
            "details": {
                "accuracy": accuracy.reason,
                "completeness": completeness.reason,
                "reflection": reflection.reason,
            },
        }
```

- [ ] **Step 3: 添加缺失的 MetricType 枚举**

检查 `python/ai_service/evals/metrics.py` 中是否已存在 `TOOL_CALL_ACCURACY`, `WORKFLOW_COMPLETENESS`, `REFLECTION_QUALITY`。如果没有，添加：

在 `MetricType` 枚举中添加：
```python
    TOOL_CALL_ACCURACY = "tool_call_accuracy"
    WORKFLOW_COMPLETENESS = "workflow_completeness"
    REFLECTION_QUALITY = "reflection_quality"
```

- [ ] **Step 4: 运行测试**

```bash
cd /data/tmp/.worktrees/ehs-interview/python
uv run pytest tests/evals/test_agent_evaluator.py -v
```

Expected: All 9 tests pass.

- [ ] **Step 5: Commit**

```bash
git add python/ai_service/evals/agent_evaluator.py python/ai_service/evals/metrics.py python/tests/evals/test_agent_evaluator.py
git commit -m "feat(agent-evals): add AgentEvaluator for four-level agent workflow assessment"
```

---

### Task 8: 更新 docker-compose 并添加 README 演示脚本

**Files:**
- Create: `infra/k8s/README.md`
- Modify: `docker-compose.yml` (添加 LangFuse 启用)

- [ ] **Step 1: K8s 部署 README**

创建 `infra/k8s/README.md`:
```markdown
# EHS K8s 部署指南

## 前置条件

1. 安装 K3s（轻量 K8s）:
```bash
curl -sfL https://get.k3s.io | sh -
```

2. 安装 Istio:
```bash
curl -L https://istio.io/downloadIstio | sh -
cd istio-*
export PATH=$PWD/bin:$PATH
istioctl install --set profile=minimal -y
```

3. 构建 Docker 镜像:
```bash
cd /data/tmp/.worktrees/ehs-interview
docker compose build java-backend ai-service frontend
```

## 部署

```bash
# 部署所有服务
kubectl apply -k infra/k8s/services/

# 部署 Istio 配置
kubectl apply -k infra/k8s/istio/

# 部署监控
kubectl apply -k infra/k8s/monitoring/
```

## 验证

```bash
# 检查 Pod 状态
kubectl get pods -n ehs-system

# 检查 Sidecar 注入（每个 Pod 应有 2/2 containers）
kubectl get pods -n ehs-system -o jsonpath='{range .items[*]}{.metadata.name}: {.spec.containers[*].name}{"\n"}{end}'

# Istio 分析
istioctl analyze -n ehs-system

# 查看服务日志
kubectl logs -f deployment/ehs-java-backend -n ehs-system
kubectl logs -f deployment/ehs-ai-service -n ehs-system
```

## 面试演示

| 演示内容 | URL/命令 |
|---------|---------|
| 前端页面 | `kubectl port-forward svc/ehs-frontend 80:80 -n ehs-system` → http://localhost |
| Grafana | `kubectl port-forward svc/ehs-grafana 3000:3000 -n ehs-system` → http://localhost:3000 |
| LangFuse | `kubectl port-forward svc/ehs-langfuse 3001:3000 -n ehs-system` → http://localhost:3001 |
| MLflow | `kubectl port-forward svc/ehs-mlflow 5000:5000 -n ehs-system` → http://localhost:5000 |
| Prometheus | `kubectl port-forward svc/ehs-prometheus 9090:9090 -n ehs-system` → http://localhost:9090 |
| Kiali 拓扑 | `istioctl dashboard kiali` |
```

- [ ] **Step 2: Commit**

```bash
git add infra/k8s/README.md
git commit -m "docs: add K8s deployment guide and interview demo instructions"
```

---

## 任务依赖关系

```
Task 1 (K8s base) → Task 2 (Services) → Task 3 (Istio) → Task 4 (Monitoring)
                                                       → Task 5 (LangFuse)
                                                       → Task 6 (MLflow)
                                                       → Task 8 (README)
Task 2 (Services) → Task 7 (AgentEvals, 独立 Python 模块)
```
