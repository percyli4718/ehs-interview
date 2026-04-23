"""
预案检索 Agent
调用 GraphRAG 三路召回检索应急预案

注意：GraphRAG 需要 Elasticsearch、Milvus、Neo4j 服务运行
如果服务不可用，将返回 0 条预案（降级处理）
"""
import logging
import asyncio
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor
from ai_service.rag.graph_rag_service import GraphRAGService
from ai_service.rag.retrievers.base import Document
from .state import AgentState, TaskState

logger = logging.getLogger(__name__)

# 默认配置
DEFAULT_TOP_K: int = 5

# GraphRAG 服务实例（单例）
_graph_rag_service: GraphRAGService = None
_executor: ThreadPoolExecutor = None


def _get_graph_rag_service() -> GraphRAGService:
    """获取 GraphRAG 服务单例"""
    global _graph_rag_service
    if _graph_rag_service is None:
        _graph_rag_service = GraphRAGService()
    return _graph_rag_service


def _run_async_in_thread(coro):
    """在线程池中运行异步代码"""
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()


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

    降级处理：
    - 如果 GraphRAG 服务不可用，返回 0 条预案
    - 不影响后续路径规划和资源调度
    """
    global _executor

    context = state.get("context", {})
    incident_type = context.get("incident_type", "fire")
    incident_level = context.get("incident_level", "IV")

    # 构建检索查询
    query = _build_search_query(incident_type, incident_level)

    logger.info(f"[{state['task_id']}] 开始预案检索：query='{query}'")

    # 使用线程池调用 GraphRAG 异步检索
    if _executor is None:
        _executor = ThreadPoolExecutor(max_workers=1)

    try:
        # 在线程池中运行异步检索
        future = _executor.submit(
            lambda: _run_async_in_thread(_get_graph_rag_service().retrieve(query, DEFAULT_TOP_K))
        )
        documents: List[Document] = future.result(timeout=120.0)  # 120 秒超时（首次需加载 embedding 模型）
        logger.info(f"[{state['task_id']}] 预案检索完成：找到 {len(documents)} 条预案")
    except Exception as e:
        logger.error(f"[{state['task_id']}] 预案检索失败：{e}")
        documents = []

    # 提取文档内容（转换为字典格式）
    plan_contents = [
        {"id": doc.id, "content": doc.content, "score": doc.score, "source": doc.source}
        for doc in documents
    ] if documents else []

    return {
        **state,
        "current_state": TaskState.PATH_PLANNING,
        "messages": [*state["messages"], f"预案检索：找到 {len(documents)} 条相关预案"],
        "context": {
            **context,
            "retrieved_plans": plan_contents,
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
        "electrical_fire": "电气火灾",
    }

    level_map = {
        "I": "I 级响应 特别重大",
        "II": "II 级响应 重大",
        "III": "III 级响应 较大",
        "IV": "IV 级响应 一般",
    }

    # 支持中文 incident_type 直接传入
    chinese_types = (
        "火灾", "化学品泄漏", "气体泄漏", "设备故障", "电气火灾",
        "有限空间中毒", "高处坠落", "洪涝灾害", "特种设备事故",
    )
    if incident_type in chinese_types:
        type_cn = incident_type
    else:
        type_cn = type_map.get(incident_type, "事故")

    level_cn = level_map.get(incident_level, "IV 级响应")

    return f"{type_cn} 应急预案 {level_cn}"
