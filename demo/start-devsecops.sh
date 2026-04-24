#!/usr/bin/env bash
# demo/start-devsecops.sh — 一键启动 DevSecOps + MLOps + LLMOps 完整环境
#
# 启动顺序:
#   1. 基础设施（ES, Milvus, Neo4j, Postgres, Redis, MinIO, ClickHouse）
#   2. 可观测性（LangFuse, MLflow）
#   3. AI 服务
#   4. GitLab CE + Runner
#   5. Java 后端 + 前端
#
# 用法:
#   chmod +x demo/start-devsecops.sh
#   ./demo/start-devsecops.sh

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "=============================================="
echo "EHS 三柱一体平台 — 一键启动"
echo "=============================================="
echo ""
echo "项目目录: ${PROJECT_ROOT}"
echo "时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# ─── 前置检查 ──────────────────────────────────────────────────────

check_command() {
    if ! command -v "$1" &>/dev/null; then
        echo "ERROR: $1 未安装"
        echo "  安装命令: $2"
        return 1
    fi
    echo "  [OK] $1 ($( $1 --version 2>/dev/null | head -1 || echo 'version unknown' ))"
}

echo "[0/6] 前置检查..."
check_command docker "apt install docker.io 或 yum install docker" || exit 1
check_command docker-compose "apt install docker-compose 或使用 docker compose v2" || {
    # Docker Compose v2 (docker compose 而非 docker-compose)
    if ! docker compose version &>/dev/null; then
        echo "ERROR: Docker Compose 未安装"
        exit 1
    fi
    COMPOSE_CMD="docker compose"
}
COMPOSE_CMD="${COMPOSE_CMD:-docker-compose}"

echo ""

# ─── 步骤 1: 启动基础设施 ─────────────────────────────────────────

echo "[1/6] 启动基础设施（ES, Milvus, Neo4j, Postgres, Redis, MinIO, ClickHouse）..."
$COMPOSE_CMD up -d \
    elasticsearch etcd minio milvus neo4j postgres redis clickhouse 2>&1 | tail -5
echo "  基础设施启动中..."
sleep 15  # 等待健康检查

# ─── 步骤 2: 启动可观测性 ─────────────────────────────────────────

echo "[2/6] 启动可观测性（LangFuse, MLflow）..."
$COMPOSE_CMD up -d langfuse mlflow 2>&1 | tail -3
echo "  可观测性启动中..."
sleep 5

# ─── 步骤 3: 启动 AI 服务 ─────────────────────────────────────────

echo "[3/6] 启动 AI 服务..."
$COMPOSE_CMD up -d ai-service 2>&1 | tail -3
echo "  AI 服务启动中..."
sleep 5

# ─── 步骤 4: 启动 GitLab CE ────────────────────────────────────────

echo "[4/6] 启动 GitLab CE（首次启动需 3-5 分钟）..."
$COMPOSE_CMD up -d gitlab 2>&1 | tail -3
echo "  GitLab 启动中，后台继续..."

# GitLab 注册脚本在后台运行（不阻塞）
if [ -x "infra/scripts/setup-gitlab-runner.sh" ]; then
    echo "  Runner 注册将在后台执行..."
    nohup ./infra/scripts/setup-gitlab-runner.sh > /tmp/ehs-gitlab-setup.log 2>&1 &
    echo "  Runner 注册 PID: $!"
fi

# ─── 步骤 5: 启动 Java 后端 ────────────────────────────────────────

echo "[5/6] 启动 Java 后端..."
$COMPOSE_CMD up -d java-backend 2>&1 | tail -3
echo "  Java 后端启动中..."
sleep 10

# ─── 步骤 6: 启动前端 ──────────────────────────────────────────────

echo "[6/6] 启动前端..."
$COMPOSE_CMD up -d frontend 2>&1 | tail -3
echo "  前端启动中..."
sleep 3

# ─── 验证服务状态 ──────────────────────────────────────────────────

echo ""
echo "=============================================="
echo "服务状态检查"
echo "=============================================="
echo ""

# 检查关键服务
services=(
    "ehs-elasticsearch:9200"
    "ehs-milvus:19530"
    "ehs-neo4j:7474"
    "ehs-postgres:5432"
    "ehs-langfuse:3001"
    "ehs-mlflow:5001"
    "ehs-ai-service:8001"
    "ehs-java-backend:8080"
    "ehs-gitlab:8090"
    "ehs-frontend:80"
)

for svc in "${services[@]}"; do
    name="${svc%%:*}"
    port="${svc##*:}"
    if docker ps --format '{{.Names}}' | grep -q "$name"; then
        status="RUNNING"
    else
        status="STOPPED"
    fi
    echo "  ${status:8s} ${name} (port ${port})"
done

echo ""
echo "=============================================="
echo "服务地址"
echo "=============================================="
echo ""
echo "  前端演示:     http://localhost"
echo "  健康检查:     http://localhost:8080/actuator/health"
echo "  GitLab:       http://localhost:8090  (root / ehs123456)"
echo "  LangFuse:     http://localhost:3001  (LLMOps)"
echo "  MLflow:       http://localhost:5001  (MLOps)"
echo "  AI 服务:      http://localhost:8001"
echo ""
echo "  架构页面:     http://localhost/arch/compare"
echo "  监控告警:     http://localhost/arch/monitoring"
echo "  LLMOps 成本:  http://localhost/arch/llmops/cost"
echo "  MLOps 注册:   http://localhost/arch/mlops/registry"
echo "  DevSecOps:    http://localhost/arch/devsecops/pipeline"
echo ""
echo "=============================================="
echo "DevSecOps 流水线使用"
echo "=============================================="
echo ""
echo "  1. 等待 GitLab 启动完成（首次约 3-5 分钟）"
echo "  2. 执行 Runner 注册: ./infra/scripts/setup-gitlab-runner.sh"
echo "  3. 推送代码: git remote add gitlab http://localhost:8090/root/ehs-interview.git"
echo "  4. 触发 CI:   git push gitlab main"
echo ""
echo "  或者通过前端页面直接触发流水线 → DevSecOps 页面 → 运行流水线"
echo ""
echo "=============================================="
