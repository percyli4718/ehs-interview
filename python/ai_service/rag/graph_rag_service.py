"""
GraphRAG 三路召回服务
整合 Elasticsearch、Milvus、Neo4j 检索 + RRF 融合 + BGE 重排序
"""
import asyncio
import logging
from typing import List, Optional
from .retrievers.base import Document
from .retrievers.es_retriever import ESRetriever
from .retrievers.milvus_retriever import MilvusRetriever
from .retrievers.neo4j_retriever import Neo4jRetriever
from .fusion.rrf_fusion import RRFusion
from .reranker.bge_reranker import BGEReranker

logger = logging.getLogger(__name__)

# 默认配置（从环境变量读取，Docker 环境下自动使用服务名）
DEFAULT_ES_URL = "http://elasticsearch:9200"
DEFAULT_MILVUS_URI = "http://milvus:19530"
DEFAULT_NEO4J_URI = "bolt://neo4j:7687"
DEFAULT_TOP_K = 50
DEFAULT_RERANK_TOP_K = 10


class GraphRAGService:
    """
    GraphRAG 三路召回服务

    三路并行检索：
    1. Elasticsearch (BM25 全文检索)
    2. Milvus (向量语义检索)
    3. Neo4j (图谱关联检索)

    然后 RRF 融合 + BGE 重排序
    """

    def __init__(
        self,
        es_url: str = DEFAULT_ES_URL,
        milvus_uri: str = DEFAULT_MILVUS_URI,
        neo4j_uri: str = DEFAULT_NEO4J_URI,
    ):
        self.es_retriever = ESRetriever(es_url)
        self.milvus_retriever = MilvusRetriever(milvus_uri)
        self.neo4j_retriever = Neo4jRetriever(neo4j_uri)
        self.rrf_fusion = RRFusion(k=60)
        self.bge_reranker = BGEReranker()

    async def retrieve(self, query: str, top_k: int = DEFAULT_TOP_K) -> List[Document]:
        """
        异步检索：三路并行 + RRF 融合 + BGE 重排序

        Args:
            query: 检索查询
            top_k: 返回文档数量

        Returns:
            重排序后的 Top-K 文档
        """
        # 三路并行检索（每路独立超时）
        es_task = self._search_with_timeout(self.es_retriever, query, top_k)
        milvus_task = self._search_with_timeout(self.milvus_retriever, query, top_k)
        neo4j_task = self._search_with_timeout(self.neo4j_retriever, query, top_k)

        es_results, milvus_results, neo4j_results = await asyncio.gather(
            es_task, milvus_task, neo4j_task, return_exceptions=True
        )

        # 处理异常
        if isinstance(es_results, Exception):
            logger.error(f"ES 检索失败：{es_results}")
            es_results = []
        if isinstance(milvus_results, Exception):
            logger.error(f"Milvus 检索失败：{milvus_results}")
            milvus_results = []
        if isinstance(neo4j_results, Exception):
            logger.error(f"Neo4j 检索失败：{neo4j_results}")
            neo4j_results = []

        # RRF 融合
        fused = self.rrf_fusion.merge([es_results, milvus_results, neo4j_results])

        # BGE-Reranker 重排序（Top50 → Top10）
        reranked = await self.bge_reranker.rerank(query, fused[:top_k])

        return reranked[:DEFAULT_RERANK_TOP_K]

    def retrieve_sync(self, query: str, top_k: int = DEFAULT_TOP_K) -> List[Document]:
        """
        同步检索（用于同步调用场景）

        在 FastAPI 异步环境中，使用 asyncio.new_event_loop() 创建独立循环

        Args:
            query: 检索查询
            top_k: 返回文档数量

        Returns:
            重排序后的 Top-K 文档
        """
        # 总是创建新的事件循环，避免与 FastAPI 的事件循环冲突
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(self.retrieve(query, top_k))
        finally:
            loop.close()

    async def _search_with_timeout(
        self,
        retriever,
        query: str,
        top_k: int,
        timeout: float = 30.0,
    ) -> List[Document]:
        """带超时的检索（单路故障不影响整体）"""
        try:
            return await asyncio.wait_for(retriever.search(query, top_k), timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning(f"{retriever.__class__.__name__} timeout after {timeout}s")
            return []
        except Exception as e:
            logger.error(f"{retriever.__class__.__name__} failed: {e}")
            return []

    async def close(self):
        """关闭所有连接"""
        await self.es_retriever.close()
        self.milvus_retriever.close()
        await self.neo4j_retriever.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
