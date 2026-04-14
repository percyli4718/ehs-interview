"""
预案检索 Agent
调用 GraphRAG 三路召回检索应急预案
"""
import logging
from typing import Dict, Any, List
from ai_service.rag.retrievers.base import Document
from ai_service.rag.graph_rag_service import GraphRAGService
from .state import AgentState, TaskState

logger = logging.getLogger(__name__)

# 默认配置
DEFAULT_TOP_K: int = 5


def plan_retrieval_node(state: AgentState) -> AgentState:
    """
    预案检索节点

    职责:
    1. 基于事故类型和等级构建检索查询
    2. 调用 GraphRAG 三路召回（ES + Milvus + Neo4j）
    3. RRF 融合 + BGE 重排序
    4. 返回 Top-K 应急预案

    输入：事故类型、事故等级
    输出：检索到的应急预案（Top-K）
    """
    context = state.get("context", {})
    incident_type = context.get("incident_type", "fire")
    incident_level = context.get("incident_level", "IV")

    # 构建检索查询
    query = _build_search_query(incident_type, incident_level)

    logger.info(f"[{state['task_id']}] 开始预案检索：query='{query}'")

    # 调用 GraphRAG 检索
    try:
        rag_service = GraphRAGService()
        documents = rag_service.retrieve_sync(query, top_k=DEFAULT_TOP_K)
        logger.info(f"[{state['task_id']}] 预案检索完成：找到 {len(documents)} 条预案")
    except Exception as e:
        logger.error(f"[{state['task_id']}] 预案检索失败：{e}")
        documents = []

    return {
        **state,
        "current_state": TaskState.PATH_PLANNING,
        "messages": [*state["messages"], f"预案检索：找到 {len(documents)} 条相关预案"],
        "context": {
            **context,
            "retrieved_plans": [
                {"id": d.id, "content": d.content, "score": d.score, "source": d.source}
                for d in documents
            ],
            "search_query": query,
        }
    }


def _build_search_query(incident_type: str, incident_level: str) -> str:
    """构建检索查询"""
    type_map = {
        "fire": "火灾",
        "gas_leak": "气体泄漏",
        "equipment": "设备故障",
        "chemical": "化学品泄漏",
    }

    level_map = {
        "I": "I 级响应 特别重大",
        "II": "II 级响应 重大",
        "III": "III 级响应 较大",
        "IV": "IV 级响应 一般",
    }

    type_cn = type_map.get(incident_type, "事故")
    level_cn = level_map.get(incident_level, "IV 级响应")

    return f"{type_cn} 应急预案 {level_cn}"
