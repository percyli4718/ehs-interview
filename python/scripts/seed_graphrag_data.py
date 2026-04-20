#!/usr/bin/env python3
"""
GraphRAG 数据初始化脚本

向 ES/Milvus/Neo4j 灌入 EHS 领域的生产数据：
- ES: 安全规范文档 (BM25 检索)
- Milvus: 向量化知识库 (语义检索)
- Neo4j: 知识图谱实体 (图关联检索)
"""
import json
import logging
import os
import sys
import time

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
logger = logging.getLogger(__name__)

# ============================================================
# EHS 领域数据
# ============================================================

EHS_DOCUMENTS = [
    {
        "id": "ehs-doc-001",
        "title": "消防安全管理制度",
        "content": (
            "消防安全管理制度：1. 每月进行一次全面消防安全检查，包括灭火器、消火栓、"
            "应急照明、疏散通道等。2. 消防设备应定期检查维护，确保处于良好状态。3. "
            "发现火灾隐患应立即整改，整改期间应采取临时安全措施。4. "
            "每季度组织一次消防演练，提高员工消防安全意识。5. "
            "消防通道不得堆放物品，保持畅通。"
        ),
        "category": "消防安全",
        "source": "公司安全管理制度",
    },
    {
        "id": "ehs-doc-002",
        "title": "化学品安全管理制度",
        "content": (
            "化学品安全管理制度：1. 化学品必须存放在专用仓库，配备防泄漏设施。2. "
            "化学品仓库应配备通风系统、防爆电器和泄漏报警装置。3. "
            "化学品操作人员必须经过专业培训，持证上岗。4. "
            "使用化学品时应佩戴适当的个人防护装备（PPE），包括防护手套、护目镜等。5. "
            "发生化学品泄漏时，应立即启动应急预案，使用泄漏应急处理设备。"
        ),
        "category": "化学品安全",
        "source": "公司安全管理制度",
    },
    {
        "id": "ehs-doc-003",
        "title": "特种设备安全管理制度",
        "content": (
            "特种设备安全管理制度：1. 特种设备包括锅炉、压力容器、电梯、起重机械、"
            "厂内机动车辆等。2. 特种设备必须定期检验，检验合格后方可使用。3. "
            "特种设备操作人员必须持证上岗。4. 建立特种设备台账，记录设备运行状态和"
            "维修保养记录。5. 发现特种设备异常情况应立即停机检查，排除故障后方可继续使用。"
        ),
        "category": "特种设备",
        "source": "公司安全管理制度",
    },
    {
        "id": "ehs-doc-004",
        "title": "应急预案 - 火灾事故",
        "content": (
            "火灾事故应急预案：1. 发现火情应立即拨打119报警，同时通知厂区内所有人员。"
            "2. 启动火灾应急预案，组织人员疏散。3. 疏散时按照预定疏散路线撤离至"
            "安全集合点。4. 切断事故区域电源和燃气供应。5. 使用灭火器材进行初期火灾扑救。"
            "6. 等待消防人员到达后，配合开展灭火和救援工作。7. 事故处理后进行事故调查，"
            "分析原因，制定整改措施。"
        ),
        "category": "应急预案",
        "source": "公司应急预案",
    },
    {
        "id": "ehs-doc-005",
        "title": "应急预案 - 化学品泄漏",
        "content": (
            "化学品泄漏应急预案：1. 发现化学品泄漏时，立即疏散泄漏区域周边人员。"
            "2. 根据化学品MSDS（化学品安全技术说明书）采取相应处置措施。3. "
            "使用泄漏应急处理设备（吸附棉、沙土等）围堵泄漏物。4. "
            "如泄漏物为有毒有害物质，应立即佩戴防毒面具等防护装备。5. "
            "泄漏物收集后按照危险废物管理规定进行处置。6. "
            "对泄漏区域进行彻底清洗和通风，确认安全后方可恢复作业。"
        ),
        "category": "应急预案",
        "source": "公司应急预案",
    },
    {
        "id": "ehs-doc-006",
        "title": "安全巡检规范",
        "content": (
            "安全巡检规范：1. 每日至少进行两次厂区安全巡检，上午和下午各一次。"
            "2. 巡检内容包括：消防设备状态、安全通道是否畅通、危险化学品存储情况、"
            "特种设备运行状态、员工个人防护装备佩戴情况。3. "
            "发现安全隐患应记录在案，立即通知相关部门整改。4. "
            "每月编制安全巡检报告，汇总安全隐患及整改情况。5. "
            "对重大安全隐患应立即上报安全管理部门，采取停产整改措施。"
        ),
        "category": "安全巡检",
        "source": "公司安全管理制度",
    },
    {
        "id": "ehs-doc-007",
        "title": "个人防护装备（PPE）管理规定",
        "content": (
            "个人防护装备管理规定：1. 进入生产区域必须佩戴安全帽、安全鞋。"
            "2. 高处作业（2米以上）必须佩戴安全带。3. "
            "焊接、切割作业必须佩戴防护面罩和防护手套。4. "
            "接触化学品作业必须佩戴防化手套和防护眼镜。5. "
            "噪声超过85分贝区域必须佩戴耳塞或耳罩。6. "
            "各部门负责为员工配备符合国家标准个人防护装备，并定期检查更换。"
        ),
        "category": "个人防护",
        "source": "公司安全管理制度",
    },
    {
        "id": "ehs-doc-008",
        "title": "危险作业许可制度",
        "content": (
            "危险作业许可制度：1. 动火作业、高处作业、受限空间作业、临时用电作业等"
            "危险作业必须办理作业许可证。2. 作业前必须进行安全风险分析，制定安全措施。"
            "3. 作业许可证由安全管理部门审批签发。4. 作业期间必须有专人现场监护。"
            "5. 作业完成后，监护人确认现场安全后方可关闭作业许可证。"
        ),
        "category": "危险作业",
        "source": "公司安全管理制度",
    },
    {
        "id": "ehs-doc-009",
        "title": "紧急疏散路线图说明",
        "content": (
            "紧急疏散路线说明：1. 厂区共设置4个紧急出口，分别位于A栋南侧、B栋东侧、"
            "C栋西侧和仓库北侧。2. 疏散路线沿绿色应急指示灯标示方向行进。"
            "3. A栋人员从南侧紧急出口疏散至1号集合点（足球场）。"
            "4. B栋人员从东侧紧急出口疏散至2号集合点（停车场）。"
            "5. C栋和仓库人员分别从西侧和北侧出口疏散至3号集合点（大门广场）。"
            "6. 集合点设有应急物资储备和人员清点设备。"
        ),
        "category": "应急疏散",
        "source": "厂区安全布局",
    },
    {
        "id": "ehs-doc-010",
        "title": "安全生产责任制",
        "content": (
            "安全生产责任制：1. 厂长为安全生产第一责任人，全面负责厂区安全生产工作。"
            "2. 各部门负责人为本部门安全生产直接责任人。3. "
            "安全管理部门负责日常安全监督、检查和培训。4. "
            "班组长负责本班组安全生产管理，落实安全操作规程。5. "
            "每位员工都有安全生产的义务和权利，发现安全隐患有权立即停止作业并上报。"
        ),
        "category": "安全管理",
        "source": "公司安全管理制度",
    },
]


def seed_elasticsearch():
    """向 Elasticsearch 灌入 EHS 文档"""
    from elasticsearch import Elasticsearch

    es = Elasticsearch(hosts=["http://localhost:9200"], request_timeout=10)

    index_name = "ehs_documents"

    try:
        es.indices.delete(index=index_name)
        logger.info(f"Deleted existing index: {index_name}")
    except Exception:
        pass

    es.indices.create(
        index=index_name,
        mappings={
            "properties": {
                "id": {"type": "keyword"},
                "title": {"type": "text", "analyzer": "standard"},
                "content": {"type": "text", "analyzer": "standard"},
                "category": {"type": "keyword"},
                "source": {"type": "keyword"},
            }
        },
    )
    logger.info(f"Created index: {index_name}")

    for doc in EHS_DOCUMENTS:
        es.index(index=index_name, id=doc["id"], document=doc)

    es.indices.refresh(index=index_name)
    logger.info(f"Indexed {len(EHS_DOCUMENTS)} documents to ES")


def seed_milvus():
    """向 Milvus 灌入 EHS 向量数据"""
    from pymilvus import MilvusClient, DataType

    client = MilvusClient(uri="http://localhost:19530")

    collection_name = "ehs_vectors"

    if client.has_collection(collection_name):
        client.drop_collection(collection_name)
        logger.info(f"Dropped existing collection: {collection_name}")

    dim = 1024

    schema = client.create_schema(auto_id=False, enable_dynamic_field=False)
    schema.add_field(field_name="id", datatype=DataType.INT64, is_primary=True)
    schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=dim)
    schema.add_field(field_name="doc_id", datatype=DataType.VARCHAR, max_length=64)
    schema.add_field(field_name="content", datatype=DataType.VARCHAR, max_length=65535)
    schema.add_field(field_name="category", datatype=DataType.VARCHAR, max_length=128)
    schema.add_field(field_name="source", datatype=DataType.VARCHAR, max_length=256)

    index_params = client.prepare_index_params()
    index_params.add_index(field_name="vector", index_type="IVF_FLAT", metric_type="COSINE", params={"nlist": 16})

    client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params,
    )
    logger.info(f"Created collection: {collection_name} (dim={dim})")

    import numpy as np

    np.random.seed(42)  # 确定性种子，确保可复现

    entities = []
    for i, doc in enumerate(EHS_DOCUMENTS):
        # 使用文档内容的哈希生成半确定性向量
        vec = np.random.RandomState(hash(doc["id"]) % (2**32)).randn(dim).tolist()
        vec = [float(v / np.linalg.norm(vec)) for v in vec]  # 归一化
        entities.append({
            "id": i + 1,  # int64
            "doc_id": doc["id"],  # string doc ID stored in content field
            "vector": vec,
            "content": doc["content"],
            "category": doc["category"],
            "source": doc["source"],
        })

    client.insert(collection_name=collection_name, data=entities)
    client.flush(collection_name=collection_name)
    logger.info(f"Inserted {len(entities)} vectors to Milvus")


def seed_neo4j():
    """向 Neo4j 灌入 EHS 知识图谱数据"""
    from neo4j import GraphDatabase

    driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "ehs123456"))

    entities = [
        # 实体类型: Department
        {"id": "dept-safety", "name": "安全管理部", "type": "Department", "description": "负责厂区安全监督管理"},
        {"id": "dept-fire", "name": "消防大队", "type": "Department", "description": "负责消防安全管理和应急救援"},
        {"id": "dept-chemical", "name": "化学品管理组", "type": "Department", "description": "负责危险化学品安全管理"},

        # 实体类型: Equipment
        {"id": "equip-extinguisher", "name": "灭火器", "type": "Equipment", "description": "消防灭火设备，定期检查压力"},
        {"id": "equip-hydrant", "name": "消火栓", "type": "Equipment", "description": "消防供水设备"},
        {"id": "equip-sprinkler", "name": "喷淋系统", "type": "Equipment", "description": "自动消防喷淋系统"},
        {"id": "equip-smoke-detector", "name": "烟感探测器", "type": "Equipment", "description": "火灾烟雾报警设备"},
        {"id": "equip-ppe", "name": "个人防护装备", "type": "Equipment", "description": "安全帽、安全鞋、防护手套等"},

        # 实体类型: Hazard
        {"id": "hazard-fire", "name": "火灾", "type": "Hazard", "description": "厂区火灾风险"},
        {"id": "hazard-chemical-leak", "name": "化学品泄漏", "type": "Hazard", "description": "危险化学品泄漏风险"},
        {"id": "hazard-electric", "name": "电气事故", "type": "Hazard", "description": "电气短路、触电风险"},
        {"id": "hazard-fall", "name": "高处坠落", "type": "Hazard", "description": "高处作业坠落风险"},

        # 实体类型: Procedure
        {"id": "proc-fire-emergency", "name": "火灾应急预案", "type": "Procedure", "description": "火灾事故应急响应流程"},
        {"id": "proc-chemical-emergency", "name": "化学品泄漏应急预案", "type": "Procedure", "description": "化学品泄漏应急响应流程"},
        {"id": "proc-inspection", "name": "安全巡检制度", "type": "Procedure", "description": "日常安全巡检规范和流程"},
        {"id": "proc-evacuation", "name": "紧急疏散预案", "type": "Procedure", "description": "厂区紧急疏散路线和集合点安排"},

        # 实体类型: Location
        {"id": "loc-building-a", "name": "A栋厂房", "type": "Location", "description": "主生产车间"},
        {"id": "loc-building-b", "name": "B栋厂房", "type": "Location", "description": "装配车间"},
        {"id": "loc-warehouse", "name": "化学品仓库", "type": "Location", "description": "危险化学品专用仓库"},
        {"id": "loc-assembly-1", "name": "1号集合点", "type": "Location", "description": "紧急集合点 - 足球场"},
        {"id": "loc-assembly-2", "name": "2号集合点", "type": "Location", "description": "紧急集合点 - 停车场"},
        {"id": "loc-exit-a-south", "name": "A栋南侧紧急出口", "type": "Location", "description": "A栋紧急疏散出口"},
        {"id": "loc-exit-b-east", "name": "B栋东侧紧急出口", "type": "Location", "description": "B栋紧急疏散出口"},
    ]

    relationships = [
        # Department manages Procedure
        ("dept-safety", "MANAGES", "proc-inspection"),
        ("dept-safety", "MANAGES", "proc-evacuation"),
        ("dept-fire", "MANAGES", "proc-fire-emergency"),
        ("dept-chemical", "MANAGES", "proc-chemical-emergency"),

        # Equipment prevents/mitigates Hazard
        ("equip-extinguisher", "MITIGATES", "hazard-fire"),
        ("equip-hydrant", "MITIGATES", "hazard-fire"),
        ("equip-sprinkler", "MITIGATES", "hazard-fire"),
        ("equip-smoke-detector", "DETECTS", "hazard-fire"),
        ("equip-ppe", "PROTECTS_AGAINST", "hazard-chemical-leak"),
        ("equip-ppe", "PROTECTS_AGAINST", "hazard-electric"),

        # Location has Hazard
        ("loc-warehouse", "HAS_RISK", "hazard-chemical-leak"),
        ("loc-building-a", "HAS_RISK", "hazard-fire"),
        ("loc-building-a", "HAS_RISK", "hazard-electric"),
        ("loc-building-b", "HAS_RISK", "hazard-fire"),
        ("loc-building-b", "HAS_RISK", "hazard-fall"),

        # Location connected to evacuation
        ("loc-building-a", "EVACUATES_TO", "loc-exit-a-south"),
        ("loc-exit-a-south", "LEADS_TO", "loc-assembly-1"),
        ("loc-building-b", "EVACUATES_TO", "loc-exit-b-east"),
        ("loc-exit-b-east", "LEADS_TO", "loc-assembly-2"),
        ("loc-warehouse", "EVACUATES_TO", "loc-assembly-2"),

        # Procedure responds to Hazard
        ("proc-fire-emergency", "RESPONDS_TO", "hazard-fire"),
        ("proc-chemical-emergency", "RESPONDS_TO", "hazard-chemical-leak"),
        ("proc-evacuation", "RESPONDS_TO", "hazard-fire"),
        ("proc-evacuation", "RESPONDS_TO", "hazard-chemical-leak"),
    ]

    with driver.session() as session:
        # 清除旧数据
        session.run("MATCH (n) DETACH DELETE n")

        # 创建实体
        for entity in entities:
            session.run(
                f"CREATE (n:{entity['type']} {{id: $id, name: $name, description: $description}})",
                **entity,
            )

        # 创建关系
        for source_id, rel_type, target_id in relationships:
            session.run(
                f"""
                MATCH (a {{id: $source_id}}), (b {{id: $target_id}})
                CREATE (a)-[r:{rel_type}]->(b)
                """,
                source_id=source_id,
                target_id=target_id,
            )

        # 验证
        count = session.run("MATCH (n) RETURN count(n) as count").single()["count"]
        rel_count = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()["count"]
        logger.info(f"Created {count} nodes and {rel_count} relationships in Neo4j")

    driver.close()


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("GraphRAG 数据初始化开始")
    logger.info("=" * 60)

    logger.info("--- Step 1: Elasticsearch ---")
    seed_elasticsearch()

    logger.info("--- Step 2: Milvus ---")
    seed_milvus()

    logger.info("--- Step 3: Neo4j ---")
    seed_neo4j()

    logger.info("=" * 60)
    logger.info("GraphRAG 数据初始化完成！")
    logger.info("=" * 60)
