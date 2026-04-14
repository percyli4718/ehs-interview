#!/bin/bash
# scripts/down.sh - 停止所有服务

set -e

echo "🛑 停止 EHS 智能安保决策中台..."

docker-compose down

echo "✅ 所有服务已停止"
echo ""
echo "💡 如需删除数据卷，运行:"
echo "   docker volume rm ehs-interview_es_data"
echo "   docker volume rm ehs-interview_milvus_data"
echo "   docker volume rm ehs-interview_etcd_data"
echo "   docker volume rm ehs-interview_minio_data"
echo "   docker volume rm ehs-interview_neo4j_data"
echo "   docker volume rm ehs-interview_neo4j_logs"
echo "   docker volume rm ehs-interview_pg_data"
echo "   docker volume rm ehs-interview_redis_data"
