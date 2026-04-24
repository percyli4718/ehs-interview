#!/bin/bash
# demo/start.sh - EHS 智能安保决策中台 一键启动脚本
# 用途：面试演示时一键启动所有服务
# 前置条件：Docker + docker-compose 已安装

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "============================================"
echo "  EHS 智能安保决策中台 - 一键启动"
echo "============================================"
echo ""

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装，请先安装 Docker"
    exit 1
fi

if ! command -v docker compose &> /dev/null && ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose 未安装，请先安装 docker-compose"
    exit 1
fi

# 加载应用镜像（如果 tar.gz 存在）
if [ -f "$SCRIPT_DIR/ehs-app-images.tar.gz" ]; then
    echo "📦 加载应用镜像..."
    docker load < "$SCRIPT_DIR/ehs-app-images.tar.gz"
    echo "✅ 镜像加载完成"
    echo ""
fi

cd "$PROJECT_DIR"

# 启动所有服务
echo "🚀 启动所有服务..."
docker compose up -d

echo ""
echo "⏳ 等待服务就绪..."
sleep 15

# 检查服务状态
echo ""
echo "============================================"
echo "  服务状态"
echo "============================================"
docker compose ps

echo ""
echo "============================================"
echo "  访问地址"
echo "============================================"
echo "  🌐 前端:        http://localhost"
echo "  🔧 Java 后端:   http://localhost:8080"
echo "  🤖 AI 服务:     http://localhost:8001"
echo "  📊 LangFuse:    http://localhost:3001"
echo "  🧪 MLflow:      http://localhost:5001"
echo "  🔍 ES:          http://localhost:9200"
echo "  📦 Milvus:      http://localhost:19530"
echo "  🕸️  Neo4j:       http://localhost:7474"
echo "  🗄️  MinIO:       http://localhost:9000"
echo ""
echo "💡 停止服务: docker compose down"
echo "💡 查看日志: docker compose logs -f <service-name>"
echo "============================================"
