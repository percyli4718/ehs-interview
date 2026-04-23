#!/usr/bin/env python3
"""
数据灌入脚本 — 向 ES、Milvus、Neo4j 灌入 EHS 测试数据

Usage:
    python scripts/seed_data.py              # 灌入默认 10 篇 EHS 文档
    python scripts/seed_data.py --seed-only  # 只灌入，不重建索引

环境变量:
    ES_URL:         Elasticsearch URL (default: http://localhost:9200)
    MILVUS_URI:     Milvus URI (default: http://localhost:19530)
    NEO4J_URI:      Neo4j URI (default: bolt://localhost:7687)
    NEO4J_PASSWORD: Neo4j 密码 (default: ehs123456)
"""
import os
import sys
import json
import asyncio
import hashlib
import logging
from typing import List, Dict, Any
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────
# 预设 EHS 文档数据
# ──────────────────────────────────────────────────────────────
EHS_DOCUMENTS = [
    {
        "id": "ehs-doc-001",
        "title": "消防安全管理规定",
        "content": "消防安全管理规定：为确保消防安全，预防和减少火灾危害，制定本规定。各单位应当建立消防安全责任制，明确消防安全责任人，定期开展消防安全检查，配备必要的消防设施和器材。仓库区域应当设置火灾自动报警系统和自动灭火系统，保持疏散通道畅通。",
        "category": "消防安全",
        "keywords": ["火灾", "消防", "报警系统", "灭火", "疏散"],
        "metadata": {"source": "国家消防法", "version": "2024-v1", "priority": "high"},
    },
    {
        "id": "ehs-doc-002",
        "title": "危险化学品安全管理条例",
        "content": "危险化学品安全管理条例：为了加强危险化学品的安全管理，预防和减少危险化学品事故，保障人民群众生命财产安全，制定本条例。危险化学品的生产、储存、使用、经营和运输应当遵守安全第一、预防为主、综合治理的方针。",
        "category": "化学品安全",
        "keywords": ["危险化学品", "化学品管理", "安全", "预防"],
        "metadata": {"source": "国务院条例", "version": "2023-v2", "priority": "critical"},
    },
    {
        "id": "ehs-doc-003",
        "title": "安全生产应急预案编制导则",
        "content": "安全生产应急预案编制导则：为规范生产安全事故应急预案管理工作，迅速有效处置生产安全事故，依据中华人民共和国突发事件应对法制定本导则。应急预案应当包括应急组织机构及其职责、预警和预防机制、应急处置程序、应急物资储备等内容。",
        "category": "应急管理",
        "keywords": ["应急预案", "安全生产", "事故处置", "应急响应"],
        "metadata": {"source": "应急管理部", "version": "2024-v3", "priority": "high"},
    },
    {
        "id": "ehs-doc-004",
        "title": "特种设备安全监察条例",
        "content": "特种设备安全监察条例：为了加强特种设备的安全监察，防止和减少事故，保障人民群众生命和财产安全，制定本条例。特种设备包括锅炉、压力容器、压力管道、电梯、起重机械、客运索道、大型游乐设施等。使用单位应当建立特种设备安全技术档案。",
        "category": "设备安全",
        "keywords": ["特种设备", "电梯", "起重机械", "锅炉", "安全监察"],
        "metadata": {"source": "质检总局", "version": "2023-v1", "priority": "medium"},
    },
    {
        "id": "ehs-doc-005",
        "title": "厂区交通及车辆安全管理规定",
        "content": "厂区交通及车辆安全管理规定：为加强厂区内交通管理，保障员工人身安全和公司财产安全，特制定本规定。厂区内车辆限速 20km/h，所有进入厂区的外来车辆必须登记，厂区内禁止鸣笛，停车场应设置明显标识。",
        "category": "交通安全",
        "keywords": ["厂区交通", "车辆管理", "限速", "安全"],
        "metadata": {"source": "企业内部", "version": "2024-v2", "priority": "medium"},
    },
    {
        "id": "ehs-doc-006",
        "title": "职业健康管理制度",
        "content": "职业健康管理制度：为预防、控制和消除职业病危害，防治职业病，保护劳动者健康及其相关权益，根据职业病防治法制定本制度。用人单位应当建立职业健康监护档案，对接触职业病危害因素的劳动者进行上岗前、在岗期间和离岗时的职业健康检查。",
        "category": "职业健康",
        "keywords": ["职业健康", "职业病", "体检", "危害因素"],
        "metadata": {"source": "卫生健康委", "version": "2024-v1", "priority": "high"},
    },
    {
        "id": "ehs-doc-007",
        "title": "有限空间作业安全管理制度",
        "content": "有限空间作业安全管理制度：有限空间是指封闭或部分封闭，与外界相对隔离，出入口较为狭窄，自然通风不良，易造成有毒有害、易燃易爆物质积聚或氧含量不足的空间。作业前应当进行危险有害因素辨识和评估，制定有限空间作业方案。",
        "category": "作业安全",
        "keywords": ["有限空间", "作业安全", "有毒有害", "易燃易爆", "通风"],
        "metadata": {"source": "安监总局", "version": "2023-v2", "priority": "critical"},
    },
    {
        "id": "ehs-doc-008",
        "title": "建筑施工现场安全管理规范",
        "content": "建筑施工现场安全管理规范：为规范建筑施工现场安全管理，预防安全事故发生，保障施工人员生命安全，制定本规范。施工现场应当设置安全防护设施，高处作业人员必须佩戴安全带，脚手架搭设应当符合国家标准。",
        "category": "建筑施工",
        "keywords": ["建筑施工", "安全防护", "高处作业", "脚手架"],
        "metadata": {"source": "住建部", "version": "2024-v1", "priority": "high"},
    },
    {
        "id": "ehs-doc-009",
        "title": "防汛防台应急预案",
        "content": "防汛防台应急预案：为做好防汛防台工作，确保人员和财产安全，制定本预案。预警等级分为蓝色、黄色、橙色和红色四级。各部门应当建立应急值班制度，储备防汛物资，疏通排水管道，加固室外设备。",
        "category": "自然灾害",
        "keywords": ["防汛", "防台", "应急预案", "预警", "物资"],
        "metadata": {"source": "防汛指挥部", "version": "2024-v1", "priority": "high"},
    },
    {
        "id": "ehs-doc-010",
        "title": "环境保护管理制度",
        "content": "环境保护管理制度：为加强环境保护管理，预防和治理环境污染，促进可持续发展，制定本制度。各单位应当严格执行环境影响评价制度，落实三同时制度，加强废水、废气、固体废物和噪声污染防治。",
        "category": "环境保护",
        "keywords": ["环境保护", "污染", "废水", "废气", "固废", "噪声"],
        "metadata": {"source": "生态环境部", "version": "2024-v2", "priority": "medium"},
    },
    {
        "id": "ehs-doc-011",
        "title": "电力设备故障应急预案",
        "content": "电力设备故障应急预案：为快速有效地处置厂区电力设备故障事故，保障人员安全和生产连续性，制定本预案。适用范围包括变压器故障、配电柜短路、电缆起火、UPS 失效等场景。应急响应流程：立即切断故障电源、启动备用电源、设置警戒区域、排查故障原因、抢修恢复供电、记录事故报告。故障等级按影响范围分为四级：局部照明失效、单栋楼停电、多栋楼停电、全厂停电。",
        "category": "电力安全",
        "keywords": ["电力故障", "电气火灾", "停电", "变压器", "配电柜", "应急电源", "电缆"],
        "metadata": {"source": "企业内部", "version": "2024-v2", "priority": "critical"},
    },
    {
        "id": "ehs-doc-012",
        "title": "电气安全操作规程",
        "content": "电气安全操作规程：为规范电气设备操作行为，防止触电和电气火灾事故，制定本规程。操作人员必须持有电工操作证，作业前检查绝缘工具和防护装备，严禁带电作业，停送电必须执行操作票制度。配电室应当配备绝缘垫、灭火器（二氧化碳或干粉）、应急照明。高压设备周围设置安全围栏和警示标识。",
        "category": "电力安全",
        "keywords": ["电气安全", "操作规程", "绝缘", "配电室", "触电", "停电检修"],
        "metadata": {"source": "安监总局", "version": "2024-v1", "priority": "high"},
    },
]

# ──────────────────────────────────────────────────────────────
# Neo4j 图谱数据
# ──────────────────────────────────────────────────────────────
NEO4j_HAZARDS = [
    {"name": "火灾", "description": "火灾事故风险", "severity": "high", "doc_ids": ["ehs-doc-001", "ehs-doc-008"]},
    {"name": "化学品泄漏", "description": "危险化学品泄漏事故", "severity": "critical", "doc_ids": ["ehs-doc-002"]},
    {"name": "特种设备事故", "description": "特种设备故障或事故", "severity": "high", "doc_ids": ["ehs-doc-004"]},
    {"name": "有限空间中毒", "description": "有限空间内有毒有害气体中毒", "severity": "critical", "doc_ids": ["ehs-doc-007"]},
    {"name": "高处坠落", "description": "高处作业坠落事故", "severity": "high", "doc_ids": ["ehs-doc-008"]},
    {"name": "洪涝灾害", "description": "暴雨引发的洪涝灾害", "severity": "medium", "doc_ids": ["ehs-doc-009"]},
    {"name": "电气火灾", "description": "电力设备故障引发的电气火灾事故", "severity": "critical", "doc_ids": ["ehs-doc-011", "ehs-doc-012"]},
]

NEO4J_RELATIONS = [
    # (hazard_name, relation_type, target_name, target_type, target_props)
    ("火灾", "MITIGATES", "灭火器", "Equipment", {"description": "便携式灭火器材", "location": "各楼层"}),
    ("火灾", "MITIGATES", "自动报警系统", "Equipment", {"description": "火灾自动报警系统", "location": "全区"}),
    ("火灾", "PROTECTS_AGAINST", "疏散通道", "EvacuationRoute", {"description": "安全疏散通道", "capacity": "200人"}),
    ("火灾", "RESPONDS_TO", "消防安全责任人", "Person", {"name": "张伟", "role": "消防安全负责人", "phone": "13800001234"}),
    ("火灾", "MITIGATES", "消防应急预案", "Plan", {"description": "火灾应急响应预案", "level": "一级"}),
    ("火灾", "HAS_RISK", "A栋仓库", "Location", {"building": "A栋", "area": "500平方米"}),

    ("化学品泄漏", "MITIGATES", "防毒面具", "Equipment", {"description": "防毒面具", "quantity": "50套"}),
    ("化学品泄漏", "MITIGATES", "化学品储存柜", "Equipment", {"description": "专用化学品储存柜", "capacity": "200L"}),
    ("化学品泄漏", "RESPONDS_TO", "化学品管理员", "Person", {"name": "李明", "role": "化学品安全管理员", "phone": "13800005678"}),
    ("化学品泄漏", "MITIGATES", "化学品泄漏应急预案", "Plan", {"description": "化学品泄漏应急响应预案", "level": "一级"}),
    ("化学品泄漏", "HAS_RISK", "B栋实验室", "Location", {"building": "B栋", "area": "200平方米"}),

    ("特种设备事故", "MITIGATES", "定期检验制度", "Plan", {"description": "特种设备定期检验制度", "frequency": "年度"}),
    ("特种设备事故", "RESPONDS_TO", "设备管理员", "Person", {"name": "王强", "role": "特种设备管理员", "phone": "13800009012"}),
    ("特种设备事故", "HAS_RISK", "电梯机房", "Location", {"building": "各栋", "area": "电梯间"}),

    ("有限空间中毒", "MITIGATES", "气体检测仪", "Equipment", {"description": "便携式气体检测仪", "quantity": "10台"}),
    ("有限空间中毒", "MITIGATES", "通风设备", "Equipment", {"description": "强制通风设备", "capacity": "500m³/h"}),
    ("有限空间中毒", "MITIGATES", "有限空间作业许可证", "Plan", {"description": "有限空间作业许可制度", "level": "二级"}),
    ("有限空间中毒", "RESPONDS_TO", "安全监督员", "Person", {"name": "赵敏", "role": "安全监督员", "phone": "13800003456"}),

    ("高处坠落", "MITIGATES", "安全带", "Equipment", {"description": "高处作业安全带", "quantity": "100条"}),
    ("高处坠落", "MITIGATES", "脚手架标准", "Plan", {"description": "脚手架搭设标准", "standard": "GB51210"}),
    ("高处坠落", "RESPONDS_TO", "施工队长", "Person", {"name": "刘洋", "role": "施工队长", "phone": "13800007890"}),

    ("洪涝灾害", "MITIGATES", "排水泵", "Equipment", {"description": "应急排水泵", "quantity": "5台"}),
    ("洪涝灾害", "MITIGATES", "防汛物资", "Equipment", {"description": "防汛沙袋、挡水板", "quantity": "200套"}),
    ("洪涝灾害", "MITIGATES", "防汛应急预案", "Plan", {"description": "防汛防台应急预案", "level": "三级"}),

    ("电气火灾", "MITIGATES", "绝缘工具", "Equipment", {"description": "绝缘手套、绝缘靴、绝缘棒", "quantity": "20套"}),
    ("电气火灾", "MITIGATES", "二氧化碳灭火器", "Equipment", {"description": "适用于电气火灾的CO2灭火器", "quantity": "30瓶"}),
    ("电气火灾", "MITIGATES", "备用发电机", "Equipment", {"description": "柴油备用发电机，功率500kW", "capacity": "全厂"}),
    ("电气火灾", "MITIGATES", "电力设备故障应急预案", "Plan", {"description": "电力设备故障应急响应预案", "level": "一级"}),
    ("电气火灾", "PROTECTS_AGAINST", "B栋电力设备间", "EvacuationRoute", {"description": "电力设备间安全疏散通道", "capacity": "50人"}),
    ("电气火灾", "RESPONDS_TO", "电气工程师", "Person", {"name": "陈刚", "role": "电气安全负责人", "phone": "13800004567"}),
    ("电气火灾", "RESPONDS_TO", "配电室值班员", "Person", {"name": "吴磊", "role": "配电室值班员", "phone": "13800008901"}),
    ("电气火灾", "HAS_RISK", "C栋配电室", "Location", {"building": "C栋", "area": "配电室"}),
    ("电气火灾", "HAS_RISK", "变压器区域", "Location", {"building": "厂区外围", "area": "变压器站"}),
]


# ──────────────────────────────────────────────────────────────
# ES 灌入
# ──────────────────────────────────────────────────────────────
async def seed_elasticsearch(es_url: str, documents: List[Dict]) -> int:
    """灌入数据到 Elasticsearch"""
    try:
        from elasticsearch import AsyncElasticsearch
    except ImportError:
        logger.error("elasticsearch 包未安装")
        return 0

    es = AsyncElasticsearch(es_url, request_timeout=30)
    try:
        # 检查连接
        if not await es.ping():
            logger.error(f"无法连接到 Elasticsearch at {es_url}")
            return 0

        # 创建索引
        index_name = "ehs_documents"
        if await es.indices.exists(index=index_name):
            await es.indices.delete(index=index_name)
            logger.info(f"Deleted existing index: {index_name}")

        await es.indices.create(
            index=index_name,
            body={
                "mappings": {
                    "properties": {
                        "id": {"type": "keyword"},
                        "title": {"type": "text", "analyzer": "standard"},
                        "content": {"type": "text", "analyzer": "standard"},
                        "category": {"type": "keyword"},
                        "keywords": {"type": "keyword"},
                        "metadata": {"type": "object"},
                    }
                }
            },
        )
        logger.info(f"Created index: {index_name}")

        # 灌入文档
        for doc in documents:
            await es.index(index=index_name, id=doc["id"], document=doc)

        await es.indices.refresh(index=index_name)

        # 验证
        count = await es.count(index=index_name)
        logger.info(f"Elasticsearch: Indexed {count['count']} documents")
        return count["count"]
    finally:
        await es.close()


# ──────────────────────────────────────────────────────────────
# Milvus 灌入
# ──────────────────────────────────────────────────────────────
async def seed_milvus(milvus_uri: str, documents: List[Dict]) -> int:
    """灌入数据到 Milvus (使用 mock 向量)"""
    try:
        from pymilvus import MilvusClient, DataType
    except ImportError:
        logger.error("pymilvus 包未安装")
        return 0

    client = MilvusClient(milvus_uri, timeout=30)

    try:
        collection_name = "ehs_vectors"

        # 删除已存在的集合
        if collection_name in client.list_collections():
            client.drop_collection(collection_name)
            logger.info(f"Dropped existing collection: {collection_name}")

        # 创建集合 (pymilvus 2.6.x API)
        schema = client.create_schema(
            auto_id=False,
            enable_dynamic_field=True,
        )
        schema.add_field(field_name="id", datatype=DataType.VARCHAR, max_length=64, is_primary=True)
        schema.add_field(field_name="title", datatype=DataType.VARCHAR, max_length=500)
        schema.add_field(field_name="content", datatype=DataType.VARCHAR, max_length=5000)
        schema.add_field(field_name="category", datatype=DataType.VARCHAR, max_length=100)
        schema.add_field(field_name="embedding", datatype=DataType.FLOAT_VECTOR, dim=1024)

        index_params = client.prepare_index_params()
        index_params.add_index(field_name="embedding", metric_type="COSINE", index_type="AUTOINDEX")

        client.create_collection(
            collection_name=collection_name,
            schema=schema,
            index_params=index_params,
        )
        logger.info(f"Created collection: {collection_name}")

        # 灌入数据 (使用随机向量模拟 embedding)
        import random
        random.seed(42)  # 固定种子以便复现

        entities = []
        for doc in documents:
            # 生成确定性向量 (基于文档 ID 的 hash)
            hash_val = hashlib.md5(doc["id"].encode()).hexdigest()
            random.seed(int(hash_val[:8], 16))
            vector = [random.gauss(0, 1) for _ in range(1024)]

            entities.append({
                "id": doc["id"],
                "title": doc["title"],
                "content": doc["content"],
                "category": doc["category"],
                "embedding": vector,
            })

        client.insert(collection_name=collection_name, data=entities)
        client.flush(collection_name)

        # 验证
        count = client.query(collection_name=collection_name, filter="", output_fields=["count(*)"])
        logger.info(f"Milvus: Inserted {len(entities)} vectors")
        return len(entities)
    finally:
        client.close()


# ──────────────────────────────────────────────────────────────
# Neo4j 灌入
# ──────────────────────────────────────────────────────────────
async def seed_neo4j(neo4j_uri: str, neo4j_password: str) -> tuple:
    """灌入 hazard 和 relation 数据到 Neo4j"""
    try:
        from neo4j import AsyncGraphDatabase
    except ImportError:
        logger.error("neo4j 包未安装")
        return 0, 0

    driver = AsyncGraphDatabase.driver(neo4j_uri, auth=("neo4j", neo4j_password))
    try:
        await driver.verify_connectivity()

        async with driver.session() as session:
            # 清除旧数据
            await session.run("MATCH (n) DETACH DELETE n")
            logger.info("Cleared existing Neo4j data")

            # 插入 Hazard 节点
            hazard_count = 0
            for hazard in NEO4j_HAZARDS:
                await session.run(
                    """
                    MERGE (h:Hazard {name: $name})
                    SET h.description = $description,
                        h.severity = $severity,
                        h.doc_ids = $doc_ids
                    """,
                    name=hazard["name"],
                    description=hazard["description"],
                    severity=hazard["severity"],
                    doc_ids=hazard["doc_ids"],
                )
                hazard_count += 1

            logger.info(f"Neo4j: Created {hazard_count} Hazard nodes")

            # 插入关系和目标节点
            relation_count = 0
            for hazard_name, rel_type, target_name, target_type, target_props in NEO4J_RELATIONS:
                await session.run(
                    f"""
                    MATCH (h:Hazard {{name: $hazard_name}})
                    MERGE (t:{target_type} {{name: $target_name}})
                    SET t += $target_props
                    MERGE (h)-[r:{rel_type}]->(t)
                    """,
                    hazard_name=hazard_name,
                    target_name=target_name,
                    target_props=target_props,
                )
                relation_count += 1

            logger.info(f"Neo4j: Created {relation_count} relationships")

            # 验证
            node_result = await session.run("MATCH (n) RETURN count(n) AS cnt")
            node_record = await node_result.single()
            total_nodes = node_record["cnt"] if node_record else 0

            rel_result = await session.run("MATCH ()-[r]->() RETURN count(r) AS cnt")
            rel_record = await rel_result.single()
            total_rels = rel_record["cnt"] if rel_record else 0

            logger.info(f"Neo4j: Total nodes={total_nodes}, relationships={total_rels}")
            return total_nodes, total_rels
    finally:
        await driver.close()


# ──────────────────────────────────────────────────────────────
# 主入口
# ──────────────────────────────────────────────────────────────
async def main():
    es_url = os.getenv("ES_URL", "http://localhost:9200")
    milvus_uri = os.getenv("MILVUS_URI", "http://localhost:19530")
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "ehs123456")

    logger.info("=" * 60)
    logger.info("EHS 数据灌入脚本")
    logger.info(f"ES: {es_url}")
    logger.info(f"Milvus: {milvus_uri}")
    logger.info(f"Neo4j: {neo4j_uri}")
    logger.info(f"Documents: {len(EHS_DOCUMENTS)}")
    logger.info("=" * 60)

    # 1. Elasticsearch
    logger.info("\n[1/3] 灌入 Elasticsearch...")
    try:
        es_count = await seed_elasticsearch(es_url, EHS_DOCUMENTS)
        logger.info(f"  → {es_count} documents indexed")
    except Exception as e:
        logger.error(f"  → Elasticsearch 灌入失败: {e}")

    # 2. Milvus
    logger.info("\n[2/3] 灌入 Milvus...")
    try:
        mv_count = await seed_milvus(milvus_uri, EHS_DOCUMENTS)
        logger.info(f"  → {mv_count} vectors inserted")
    except Exception as e:
        logger.error(f"  → Milvus 灌入失败: {e}")

    # 3. Neo4j
    logger.info("\n[3/3] 灌入 Neo4j...")
    try:
        nodes, rels = await seed_neo4j(neo4j_uri, neo4j_password)
        logger.info(f"  → {nodes} nodes, {rels} relationships created")
    except Exception as e:
        logger.error(f"  → Neo4j 灌入失败: {e}")

    logger.info("\n" + "=" * 60)
    logger.info("数据灌入完成!")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
