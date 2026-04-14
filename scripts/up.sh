#!/bin/bash
# scripts/up.sh - 启动所有服务

set -e

echo "🚀 启动 EHS 智能安保决策中台..."

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安装"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose 未安装"
    exit 1
fi

# 创建网络
docker network create ehs-network 2>/dev/null || true

# 启动基础设施
echo "📦 启动基础设施 (Elasticsearch, Milvus, Neo4j, Postgres, Redis)..."
docker-compose up -d elasticsearch etcd minio milvus neo4j postgres redis

# 等待基础设施就绪
echo "⏳ 等待基础设施就绪..."
sleep 30

# 启动可观测性
echo "📊 启动 LangFuse..."
docker-compose up -d langfuse

echo "✅ 基础设施启动完成!"
echo ""
echo "📍 服务地址:"
echo "  - Elasticsearch: http://localhost:9200"
echo "  - Milvus:        http://localhost:19530"
echo "  - Neo4j:         http://localhost:7474 (Browser), bolt://localhost:7687"
echo "  - Postgres:      localhost:5432"
echo "  - Redis:         localhost:6379"
echo "  - LangFuse:      http://localhost:3001"
