"""
MultimodalEnhancer — converts MultimodalContext into structured query parameters
for three-path GraphRAG retrieval (Neo4j, ES, Milvus).

Key: VLM returns English terms (objects/hazards/actions) but ES documents are in Chinese.
We translate common EHS English hazard/object terms to Chinese for effective BM25 matching.
"""
from dataclasses import dataclass
from typing import Dict, List

from ai_service.multimodal.image_captioner import MultimodalContext

# 英文 EHS 术语 → 中文关键词映射
_EN_TO_ZN_HAZARDS: Dict[str, str] = {
    "fire": "火灾",
    "smoke": "烟雾",
    "active fire": "火灾",
    "heavy smoke": "浓烟",
    "poor visibility": "能见度低",
    "structural instability": "结构不稳",
    "structural damage": "结构损坏",
    "toxic fumes": "有毒烟雾",
    "smoke inhalation": "烟雾吸入",
    "reduced visibility": "能见度降低",
    "water leakage": "漏水",
    "slip hazard": "滑倒风险",
    "electrical hazard": "电气隐患",
    "chemical spill risk": "化学品泄漏风险",
    "chemical spill": "化学品泄漏",
    "improper storage": "存储不规范",
    "blocked aisle": "通道阻塞",
    "flooding": "积水",
    "alarm": "警报",
    "evacuation": "疏散",
    "explosion": "爆炸",
    "gas leak": "燃气泄漏",
}

_EN_TO_ZN_OBJECTS: Dict[str, str] = {
    "fire extinguisher": "灭火器",
    "ventilation system": "通风系统",
    "sprinkler": "喷淋",
    "pipe": "管道",
    "valve": "阀门",
    "hard hat": "安全帽",
    "safety vest": "安全背心",
    "machinery": "机械设备",
    "forklift": "叉车",
    "pallet": "托盘",
    "warehouse rack": "仓库货架",
    "safety barrier": "安全护栏",
    "chemical drum": "化学品桶",
    "warning sign": "警示标识",
    "spill kit": "泄漏应急处理包",
    "containment area": "围堰",
    "emergency exit": "紧急出口",
    "building": "建筑",
    "building interior": "建筑内部",
    "concrete pillars": "混凝土柱",
    "debris": "废墟碎片",
    "fire": "火",
    "smoke": "烟雾",
    "water": "水",
    "floor": "地面",
    "ceiling": "天花板",
    "person": "人员",
    "security camera": "监控摄像头",
}

_EN_TO_ZN_ACTIONS: Dict[str, str] = {
    "evacuating": "疏散",
    "evacuation": "疏散",
    "alarm sounding": "警报",
    "spreading": "蔓延",
    "ventilating": "通风",
    "leaking": "泄漏",
    "flooding": "淹水",
    "working": "作业",
    "inspecting": "检查",
    "transporting": "搬运",
    "parked": "停放",
    "stored": "存储",
    "monitoring": "监控",
}


def _translate_terms(terms: List[str], mapping: Dict[str, str]) -> List[str]:
    """将英文术语映射为中文，保留未映射的原文作为补充。"""
    translated = []
    for term in terms:
        term_lower = term.lower().strip()
        if term_lower in mapping:
            translated.append(mapping[term_lower])
        else:
            # 保留原文（可能是专有名词或新词）
            translated.append(term_lower)
    return translated


@dataclass
class MultimodalEnhancedQuery:
    """Enhanced multimodal query parameters for three-path retrieval."""
    neo4j_hazards_zh: List[str]  # 中文 hazard，用于 Neo4j 图谱匹配
    es_user_query: str
    es_hazard_terms_zh: List[str]  # 中文 hazard 关键词
    es_object_terms_zh: List[str]  # 中文 object 关键词
    es_hazard_terms_raw: List[str]  # 原文（英文 + 未映射项）
    es_object_terms_raw: List[str]
    milvus_enhanced_query: str  # 综合查询文本
    es_hazard_boost: float = 2.0
    es_object_boost: float = 1.5


class MultimodalEnhancer:
    """Converts MultimodalContext into structured query parameters for each retriever."""

    @staticmethod
    def enhance(query: str, context: MultimodalContext) -> MultimodalEnhancedQuery:
        hazards = list(dict.fromkeys(context.hazards))
        objects = list(dict.fromkeys(context.objects))
        actions = list(dict.fromkeys(context.actions))

        # 翻译 hazard 和 object 术语为中文
        hazard_terms_zh = _translate_terms(hazards, _EN_TO_ZN_HAZARDS)
        object_terms_zh = _translate_terms(objects, _EN_TO_ZN_OBJECTS)

        # 构建 ES 查询：中文关键词 + 原文作为补充
        es_hazard_combined = hazard_terms_zh
        es_object_combined = object_terms_zh

        # 如果 VLM 返回了中文摘要，直接用作 ES 主查询
        # 摘要包含了完整场景描述，比零散的关键词更有效
        es_primary_query = context.summary if context.summary else query

        # 构建 Milvus 语义查询：使用 VLM 中文摘要
        milvus_parts = []
        if query.strip():
            milvus_parts.append(query)
        if context.summary:
            milvus_parts.append(context.summary)
        if hazard_terms_zh:
            milvus_parts.append(f"危险: {', '.join(hazard_terms_zh)}")
        if object_terms_zh:
            milvus_parts.append(f"物体: {', '.join(object_terms_zh)}")
        action_terms_zh = _translate_terms(actions, _EN_TO_ZN_ACTIONS)
        if action_terms_zh:
            milvus_parts.append(f"动作: {', '.join(action_terms_zh)}")

        return MultimodalEnhancedQuery(
            neo4j_hazards_zh=hazard_terms_zh,
            es_user_query=es_primary_query,
            es_hazard_terms_zh=hazard_terms_zh,
            es_object_terms_zh=object_terms_zh,
            es_hazard_terms_raw=es_hazard_combined,
            es_object_terms_raw=es_object_combined,
            milvus_enhanced_query=". ".join(milvus_parts) if milvus_parts else query,
        )
