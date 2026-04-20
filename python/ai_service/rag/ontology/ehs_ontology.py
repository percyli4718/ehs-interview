# python/ai_service/rag/ontology/ehs_ontology.py
"""EHS 领域本体论定义 — 实体类型、关系类型、约束规则。"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set


class EntityClass(str, Enum):
    """EHS 本体核心类（Classes）。"""
    HAZARD = "Hazard"              # 危险源
    EQUIPMENT = "Equipment"         # 设备
    LOCATION = "Location"           # 位置
    PERSON = "Person"               # 人员角色
    PROCEDURE = "Procedure"         # 预案/规程
    CHEMICAL = "Chemical"           # 化学品
    RISK_LEVEL = "RiskLevel"        # 风险等级
    ASSEMBLY_POINT = "AssemblyPoint"  # 集合点
    REGULATION = "Regulation"       # 法规标准
    EVENT = "Event"                 # 事故事件


class RelationshipType(str, Enum):
    """EHS 本体关系类型（Relationships）。"""
    MITIGATES = "MITIGATES"                    # Procedure → Hazard
    DETECTS = "DETECTS"                        # Equipment(Detection) → Hazard
    PROTECTS_AGAINST = "PROTECTS_AGAINST"      # Equipment(Protection) → Hazard
    HAS_RISK = "HAS_RISK"                      # Location → Hazard
    EVACUATES_TO = "EVACUATES_TO"              # Location → AssemblyPoint
    LEADS_TO = "LEADS_TO"                      # Hazard → Hazard (连锁反应)
    RESPONDS_TO = "RESPONDS_TO"                # Person → Event
    MANAGES = "MANAGES"                        # Person → Location


@dataclass
class RelationshipConstraint:
    """关系约束 — 定义关系的合法主体和客体类型。"""
    domain: Set[EntityClass]        # 合法的主体类型
    range: Set[EntityClass]         # 合法的客体类型
    cardinality: str = "N:N"        # 基数约束 (1:N, N:1, N:N)
    description: str = ""


# 关系约束表 — 本体校验的核心
RELATIONSHIP_CONSTRAINTS: Dict[RelationshipType, RelationshipConstraint] = {
    RelationshipType.MITIGATES: RelationshipConstraint(
        domain={EntityClass.PROCEDURE},
        range={EntityClass.HAZARD},
        cardinality="1:N",
        description="预案缓解危险源",
    ),
    RelationshipType.DETECTS: RelationshipConstraint(
        domain={EntityClass.EQUIPMENT},
        range={EntityClass.HAZARD},
        cardinality="N:N",
        description="检测设备发现危险源",
    ),
    RelationshipType.PROTECTS_AGAINST: RelationshipConstraint(
        domain={EntityClass.EQUIPMENT},
        range={EntityClass.HAZARD},
        cardinality="N:N",
        description="防护设备防护危险源",
    ),
    RelationshipType.HAS_RISK: RelationshipConstraint(
        domain={EntityClass.LOCATION},
        range={EntityClass.HAZARD},
        cardinality="1:N",
        description="位置存在风险",
    ),
    RelationshipType.EVACUATES_TO: RelationshipConstraint(
        domain={EntityClass.LOCATION},
        range={EntityClass.ASSEMBLY_POINT},
        cardinality="1:N",
        description="位置疏散到集合点",
    ),
    RelationshipType.LEADS_TO: RelationshipConstraint(
        domain={EntityClass.HAZARD},
        range={EntityClass.HAZARD},
        cardinality="1:N",
        description="危险源导致另一危险源(连锁反应)",
    ),
    RelationshipType.RESPONDS_TO: RelationshipConstraint(
        domain={EntityClass.PERSON},
        range={EntityClass.EVENT},
        cardinality="1:N",
        description="人员响应事件",
    ),
    RelationshipType.MANAGES: RelationshipConstraint(
        domain={EntityClass.PERSON},
        range={EntityClass.LOCATION},
        cardinality="1:N",
        description="人员管理位置",
    ),
}


@dataclass
class InferenceRule:
    """推理规则 — 基于本体的图谱推理。"""
    name: str
    description: str
    cypher: str


# 预定义推理规则
INFERENCE_RULES: List[InferenceRule] = [
    InferenceRule(
        name="transitive_mitigation",
        description="如果 Procedure 缓解 Hazard1，且 Hazard1 导致 Hazard2，则 Procedure 间接缓解 Hazard2",
        cypher="""
            MATCH (p:Procedure)-[:MITIGATES]->(h1:Hazard)-[:LEADS_TO]->(h2:Hazard)
            RETURN p.name AS procedure, h2.name AS indirect_hazard
        """,
    ),
    InferenceRule(
        name="cascade_impact",
        description="某位置发生危险，找出所有关联的预案、设备和疏散路线",
        cypher="""
            MATCH (loc:Location)-[:HAS_RISK]->(h:Hazard)
            OPTIONAL MATCH (p:Procedure)-[:MITIGATES]->(h)
            OPTIONAL MATCH (e:Equipment)-[:DETECTS|PROTECTS_AGAINST]->(h)
            OPTIONAL MATCH (loc)-[:EVACUATES_TO]->(ap:AssemblyPoint)
            RETURN loc, h, collect(DISTINCT p) AS procedures,
                   collect(DISTINCT e) AS equipment,
                   collect(DISTINCT ap) AS assembly_points
        """,
    ),
    InferenceRule(
        name="equipment_coverage",
        description="找出某个位置所有未被设备覆盖的危险源",
        cypher="""
            MATCH (loc:Location)-[:HAS_RISK]->(h:Hazard)
            WHERE NOT EXISTS {
                MATCH (e:Equipment)-[:DETECTS|PROTECTS_AGAINST]->(h)
            }
            RETURN loc.name AS location, h.name AS uncovered_hazard
        """,
    ),
]


@dataclass
class EHSPromptTemplate:
    """NER 和关系抽取的 Few-shot Prompt 模板。"""
    name: str
    system_prompt: str
    examples: List[Dict] = field(default_factory=list)


NER_PROMPT_TEMPLATE = EHSPromptTemplate(
    name="ner_extraction",
    system_prompt="""你是一个 EHS（环境健康安全）领域的命名实体识别专家。

请从以下文本中识别所有实体，并按以下 10 种类型分类：
Hazard(危险源), Equipment(设备), Location(位置), Person(人员角色),
Procedure(预案/规程), Chemical(化学品), RiskLevel(风险等级),
AssemblyPoint(集合点), Regulation(法规标准), Event(事故事件)

注意：
1. 只提取文本中明确提到的实体，不要推测
2. 实体边界要完整（如"B栋3楼化学品仓库"是一个 Location，不要拆开）
3. 输出 JSON 数组格式：[{"entity": "实体文本", "type": "类型"}]
""",
    examples=[
        {
            "text": "B栋3楼化学品仓库发生乙醇泄漏，安全主管张三立即启动应急预案",
            "entities": [
                {"entity": "B栋3楼化学品仓库", "type": "Location"},
                {"entity": "乙醇", "type": "Chemical"},
                {"entity": "泄漏", "type": "Hazard"},
                {"entity": "安全主管", "type": "Person"},
                {"entity": "张三", "type": "Person"},
                {"entity": "应急预案", "type": "Procedure"},
            ]
        },
        {
            "text": "根据消防法GB50016要求，A栋每层配备2个干粉灭火器",
            "entities": [
                {"entity": "消防法", "type": "Regulation"},
                {"entity": "GB50016", "type": "Regulation"},
                {"entity": "A栋", "type": "Location"},
                {"entity": "干粉灭火器", "type": "Equipment"},
            ]
        },
    ],
)

RELATION_PROMPT_TEMPLATE = EHSPromptTemplate(
    name="relation_extraction",
    system_prompt="""你是一个 EHS（环境健康安全）领域的关系抽取专家。

请从以下文本中提取实体之间的关系。关系类型仅限于以下 8 种：

- MITIGATES: Procedure → Hazard (预案缓解危险源)
- DETECTS: Equipment → Hazard (设备检测危险源)
- PROTECTS_AGAINST: Equipment → Hazard (设备防护危险源)
- HAS_RISK: Location → Hazard (位置存在风险)
- EVACUATES_TO: Location → AssemblyPoint (位置疏散到集合点)
- LEADS_TO: Hazard → Hazard (危险源导致另一危险源)
- RESPONDS_TO: Person → Event (人员响应事件)
- MANAGES: Person → Location (人员管理位置)

约束：
1. 关系的主体和客体必须来自已识别的实体列表
2. 不要创建不在上述 8 种类型中的关系
3. 输出 JSON 格式：{"relations": [{"subject": "主体", "relation": "关系", "object": "客体"}]}
""",
)


def validate_relation(
    subject_type: EntityClass,
    relation: RelationshipType,
    object_type: EntityClass,
) -> tuple[bool, Optional[str]]:
    """校验关系是否符合本体约束。

    Args:
        subject_type: 主体的实体类型
        relation: 关系类型
        object_type: 客体的实体类型

    Returns:
        (是否合法, 错误信息)
    """
    constraint = RELATIONSHIP_CONSTRAINTS.get(relation)
    if constraint is None:
        return False, f"未知关系类型: {relation}"

    if subject_type not in constraint.domain:
        return False, (
            f"关系 {relation.value} 的主体类型不合法: "
            f"{subject_type.value} 不在 {', '.join(c.value for c in constraint.domain)} 中"
        )

    if object_type not in constraint.range:
        return False, (
            f"关系 {relation.value} 的客体类型不合法: "
            f"{object_type.value} 不在 {', '.join(c.value for c in constraint.range)} 中"
        )

    return True, None
