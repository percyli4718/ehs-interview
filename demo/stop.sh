#!/bin/bash
# demo/stop.sh - EHS 智能安保决策中台 一键停止脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "🛑 停止 EHS 智能安保决策中台..."

cd "$PROJECT_DIR"
docker compose down

echo ""
echo "✅ 所有服务已停止"
echo ""
echo "💡 如需彻底清理（删除数据卷），运行:"
echo "   docker compose down -v"
echo ""
echo "⚠️  注意：-v 会删除所有数据，包括 Elasticsearch、Milvus、Neo4j 等存储的数据"
