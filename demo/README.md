# EHS 智能安保决策中台 - 快速部署指南

## 一键启动

```bash
# 启动所有服务
bash demo/start.sh

# 停止所有服务
bash demo/stop.sh
```

## 前置条件

- Docker 20.10+
- docker-compose 2.0+ 或 Docker Compose Plugin
- 至少 8GB 可用内存

## 包含镜像

| 镜像 | 大小 | 说明 |
|------|------|------|
| ehs-interview-frontend | 63MB | React SPA + Nginx |
| ehs-interview-java-backend | 318MB | Spring WebFlux 后端 |

应用镜像已打包为 `demo/ehs-app-images.tar.gz`（186MB），首次启动时自动加载。

## 服务清单

| 服务 | 端口 | 用途 |
|------|------|------|
| frontend | :80 | React 前端 (Nginx) |
| java-backend | :8080 | Spring WebFlux 业务后端 |
| ai-service | :8001 | Python AI 服务 |
| elasticsearch | :9200 | BM25 全文检索 |
| milvus | :19530 | 向量相似度检索 |
| neo4j | :7474/:7687 | 知识图谱 |
| langfuse | :3001 | LLM 可观测性 |
| mlflow | :5001 | 实验追踪 |
| postgres | :5432 | 业务数据 |
| redis | :6379 | 缓存 |
| clickhouse | :8123 | 分析存储 |
| minio | :9000 | 对象存储 |

## 访问地址

启动后访问：

- **前端首页**: http://localhost/
- **健康检查**: http://localhost/health
- **RAG 检索**: http://localhost/
- **场景演示**: http://localhost/demo
- **LLMOps**: http://localhost/arch/llmops
- **RAG 评估**: http://localhost/arch/evals

## 完整文档

| 文档 | 路径 | 说明 |
|------|------|------|
| 用户启动手册 | `docs/用户启动手册.md` | 完整的安装、使用、故障排查指南 |
| 架构说明文档 | `docs/架构说明文档.md` | 系统架构、数据流、技术选型说明 |
| 演示走查文档 | `docs/演示走查文档.md` | 面试演示脚本，含讲解要点和常见问题 |

## 镜像迁移

在其他机器上部署：

```bash
# 1. 复制整个项目目录
# 2. 加载镜像
docker load < demo/ehs-app-images.tar.gz

# 3. 启动
bash demo/start.sh
```

## 单独导出/导入镜像

```bash
# 导出
docker save ehs-interview-frontend:latest | gzip > frontend.tar.gz
docker save ehs-interview-java-backend:latest | gzip > backend.tar.gz

# 导入
docker load < frontend.tar.gz
docker load < backend.tar.gz
```
