#!/usr/bin/env python3
"""
初始化 GraphRAG 数据
- 创建 Milvus 集合
- 创建 Elasticsearch 索引
- 创建 Neo4j 图谱节点
- 添加应急预案测试数据
"""
import sys
sys.path.insert(0, '.')

from ai_service.rag.retrievers.milvus_retriever import MilvusRetriever
from ai_service.rag.retrievers.es_retriever import ESRetriever
from ai_service.rag.retrievers.neo4j_retriever import Neo4jRetriever
from sentence_transformers import SentenceTransformer
import asyncio

# 测试应急预案数据
EMERGENCY_PLANS = [
    {
        "id": "plan_001",
        "title": "火灾事故应急预案",
        "content": "火灾事故发生时，立即启动 I 级响应，组织人员疏散，拨打 119 火警电话，使用灭火器进行初期火灾扑救，关闭相关区域电源和气源。"
    },
    {
        "id": "plan_002",
        "title": "气体泄漏应急预案",
        "content": "发现气体泄漏时，立即启动 II 级响应，疏散泄漏区域人员，关闭泄漏阀门，打开门窗通风，禁止使用明火和电器开关。"
    },
    {
        "id": "plan_003",
        "title": "化学品泄漏应急预案",
        "content": "化学品泄漏时，启动 III 级响应，穿戴防护装备，使用吸附材料围堵泄漏物，收集泄漏物至专用容器，报告环保部门。"
    },
    {
        "id": "plan_004",
        "title": "设备故障应急预案",
        "content": "设备故障时，立即停机检查，启动备用设备，通知维修人员进行抢修，记录故障原因和处理过程。"
    },
    {
        "id": "plan_005",
        "title": "触电事故应急预案",
        "content": "发生触电事故时，立即切断电源，使用绝缘物体将触电者与电源分离，进行心肺复苏，拨打 120 急救电话。"
    },
    {
        "id": "plan_006",
        "title": "高温中暑应急预案",
        "content": "发现中暑人员时，立即转移至阴凉通风处，解开衣扣降温，补充淡盐水，严重时送医治疗。"
    },
    {
        "id": "plan_007",
        "title": "机械伤害应急预案",
        "content": "发生机械伤害时，立即停机，对伤口进行止血包扎，骨折部位固定，避免随意搬动伤员，拨打 120 急救。"
    },
    {
        "id": "plan_008",
        "title": "有限空间作业应急预案",
        "content": "有限空间作业发生事故时，启动强制通风，检测氧气和有毒气体浓度，救援人员佩戴呼吸器进入，设置外部监护。"
    },
    {
        "id": "plan_009",
        "title": "电气火灾应急预案",
        "content": "电气火灾发生时，先切断电源再灭火，使用干粉或二氧化碳灭火器，禁止用水灭火，防止触电事故。"
    },
    {
        "id": "plan_010",
        "title": "暴雨洪涝应急预案",
        "content": "暴雨来临前检查排水系统，转移低洼处物资，准备沙袋和抽水泵，发生洪涝时组织人员撤离至安全地带。"
    }
]


async def init_milvus():
    """初始化 Milvus 集合和数据"""
    print("正在初始化 Milvus...")

    retriever = MilvusRetriever()
    client = retriever._get_client()
    model = retriever._get_model()

    # 检查集合是否存在
    collections = client.list_collections()
    if retriever.collection in collections:
        print(f"删除已存在的集合：{retriever.collection}")
        client.drop_collection(retriever.collection)

    # 创建集合
    print(f"创建集合：{retriever.collection}")
    client.create_collection(
        collection_name=retriever.collection,
        dimension=1024,
        metric_type="COSINE",
    )

    # 添加数据 (使用整数 ID)
    print("添加应急预案数据到 Milvus...")
    for i, plan in enumerate(EMERGENCY_PLANS):
        embedding = model.encode(plan["content"], normalize_embeddings=True)
        client.insert(
            collection_name=retriever.collection,
            data=[{
                "id": i + 1,  # 使用整数 ID
                "content": plan["content"],
                "vector": embedding
            }]
        )

    print(f"Milvus 初始化完成，已添加 {len(EMERGENCY_PLANS)} 条预案")
    retriever.close()


async def init_elasticsearch():
    """初始化 Elasticsearch 索引和数据"""
    print("正在初始化 Elasticsearch...")

    from elasticsearch import AsyncElasticsearch

    es_url = "http://localhost:9200"
    index = "ehs_documents"

    # 创建客户端（指定兼容版本）
    client = AsyncElasticsearch(
        es_url,
        headers={"accept": "application/vnd.elasticsearch+json; compatible-with=8"},
    )

    try:
        # 检查索引是否存在
        exists = await client.indices.exists(index=index)
        if exists:
            print(f"删除已存在的索引：{index}")
            await client.indices.delete(index=index)

        # 创建索引
        print(f"创建索引：{index}")
        await client.indices.create(
            index=index,
            mappings={
                "properties": {
                    "title": {"type": "text"},
                    "content": {"type": "text"},
                    "plan_id": {"type": "keyword"}
                }
            }
        )

        # 添加数据
        print("添加应急预案数据到 Elasticsearch...")
        for plan in EMERGENCY_PLANS:
            await client.index(
                index=index,
                document={
                    "title": plan["title"],
                    "content": plan["content"],
                    "plan_id": plan["id"]
                },
                id=plan["id"]
            )

        # 刷新索引
        await client.indices.refresh(index=index)

        print(f"Elasticsearch 初始化完成，已添加 {len(EMERGENCY_PLANS)} 条预案")
    except Exception as e:
        print(f"Elasticsearch 初始化失败：{e}")
    finally:
        await client.close()


async def init_neo4j():
    """初始化 Neo4j 图谱和数据"""
    print("正在初始化 Neo4j...")

    retriever = Neo4jRetriever()
    driver = await retriever._get_driver()

    try:
        # 清空现有数据
        async with driver.session() as session:
            await session.run("MATCH (n) DETACH DELETE n")

        # 创建应急预案实体
        print("添加应急预案实体到 Neo4j...")
        async with driver.session() as session:
            for plan in EMERGENCY_PLANS:
                await session.run(
                    """
                    CREATE (e:Entity:EmergencyPlan {
                        id: $id,
                        name: $name,
                        description: $description,
                        content: $content
                    })
                    """,
                    id=plan["id"],
                    name=plan["title"],
                    description=plan["content"][:50] + "...",
                    content=plan["content"]
                )

        print(f"Neo4j 初始化完成，已添加 {len(EMERGENCY_PLANS)} 条预案")
    finally:
        await retriever.close()


async def main():
    """主函数"""
    print("=" * 60)
    print("GraphRAG 数据初始化")
    print("=" * 60)

    try:
        await init_milvus()
    except Exception as e:
        print(f"Milvus 初始化失败：{e}")

    try:
        await init_elasticsearch()
    except Exception as e:
        print(f"Elasticsearch 初始化失败：{e}")

    try:
        await init_neo4j()
    except Exception as e:
        print(f"Neo4j 初始化失败：{e}")

    print("=" * 60)
    print("初始化完成")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
