#!/usr/bin/env python3
"""
RAG 搜索功能测试脚本
验证 Elasticsearch、Milvus、Neo4j 三路召回 + RRF 融合 + BGE 重排序
"""
import asyncio
import logging
from ai_service.rag.graph_rag_service import GraphRAGService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_rag_search():
    """测试 RAG 搜索功能"""
    print("=" * 60)
    print("EHS GraphRAG 搜索功能测试")
    print("=" * 60)

    # 测试查询
    test_queries = [
        "消防安全责任人职责",
        "火灾应急预案怎么编制",
        "消防设施维护保养规范",
        "仓库防火安全要求",
    ]

    async with GraphRAGService() as rag_service:
        for query in test_queries:
            print(f"\n查询：{query}")
            print("-" * 40)

            results = await rag_service.retrieve(query, top_k=50)

            print(f"返回 {len(results)} 条结果:")
            for i, doc in enumerate(results[:5], 1):
                print(f"  [{i}] 来源：{doc.source} | 评分：{doc.score:.3f}")
                print(f"      内容：{doc.content[:100]}...")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_rag_search())
