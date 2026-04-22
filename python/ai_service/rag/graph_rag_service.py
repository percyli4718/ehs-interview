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
from .multimodal_enhancer import MultimodalEnhancer
from ..multimodal.image_captioner import MultimodalContext

logger = logging.getLogger(__name__)

# 默认配置（从环境变量读取，Docker 环境下自动使用服务名）
DEFAULT_ES_URL = "http://elasticsearch:9200"
DEFAULT_MILVUS_URI = "http://milvus:19530"
DEFAULT_NEO4J_URI = "bolt://neo4j:7687"
DEFAULT_TOP_K = 50
DEFAULT_RERANK_TOP_K = 10
RETRIEVER_TIMEOUT = 60.0  # seconds per retriever (first call needs model loading)
RERANK_TIMEOUT = 60.0  # seconds for BGE reranker (first call needs model loading)
OVERALL_TIMEOUT = 120.0  # seconds for the entire retrieve call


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
        async def _safe_retrieve(retriever, timeout: float = RETRIEVER_TIMEOUT) -> List[Document]:
            """Wrapper that calls async retriever.search with timeout."""
            try:
                return await asyncio.wait_for(
                    retriever.search(query, top_k),
                    timeout=timeout
                )
            except asyncio.TimeoutError:
                logger.warning(f"{retriever.__class__.__name__} timeout after {timeout}s")
                return []
            except Exception as e:
                logger.error(f"{retriever.__class__.__name__} failed: {e}")
                return []

        es_results, milvus_results, neo4j_results = await asyncio.gather(
            _safe_retrieve(self.es_retriever),
            _safe_retrieve(self.milvus_retriever),
            _safe_retrieve(self.neo4j_retriever),
        )

        # RRF 融合
        fused = self.rrf_fusion.merge([es_results, milvus_results, neo4j_results])

        # BGE-Reranker 重排序（Top50 → Top10）
        try:
            reranked = await asyncio.wait_for(
                asyncio.to_thread(self.bge_reranker.rerank_sync, query, fused[:top_k]),
                timeout=RERANK_TIMEOUT
            )
        except asyncio.TimeoutError:
            logger.warning("BGE Reranker timeout, falling back to original ranking")
            reranked = sorted(fused[:DEFAULT_RERANK_TOP_K], key=lambda d: d.score, reverse=True)
        except Exception as e:
            logger.error(f"Reranker failed: {e}")
            reranked = sorted(fused[:DEFAULT_RERANK_TOP_K], key=lambda d: d.score, reverse=True)

        return reranked

    async def multimodal_retrieve(
        self,
        query: str,
        context: MultimodalContext,
        top_k: int = DEFAULT_TOP_K,
    ) -> List[Document]:
        """多模态增强的三路检索。

        Args:
            query: 原始文本查询
            context: MultimodalContext 多模态上下文
            top_k: 返回文档数量

        Returns:
            重排序后的 Top-K 文档
        """
        enhanced = MultimodalEnhancer.enhance(query, context)

        logger.info(
            f"Multimodal retrieve: query='{query}', hazards_zh={enhanced.neo4j_hazards_zh}, "
            f"objects_zh={enhanced.es_object_terms_zh}"
        )
        logger.info(
            f"ES hazard terms (zh): {enhanced.es_hazard_terms_zh}, "
            f"ES object terms (zh): {enhanced.es_object_terms_zh}"
        )

        async def _safe_retrieve(coroutine, name: str) -> List[Document]:
            try:
                return await asyncio.wait_for(coroutine, timeout=RETRIEVER_TIMEOUT)
            except asyncio.TimeoutError:
                logger.warning(f"{name} timeout after {RETRIEVER_TIMEOUT}s")
                return []
            except Exception as e:
                logger.error(f"{name} failed: {e}")
                return []

        neo4j_task = _safe_retrieve(
            self.neo4j_retriever.search_hazards(enhanced.neo4j_hazards_zh, depth=3),
            "Neo4j hazard search",
        )
        es_task = _safe_retrieve(
            self.es_retriever.search_with_boost(
                enhanced.es_user_query,
                enhanced.es_hazard_terms_zh,
                enhanced.es_object_terms_zh,
                enhanced.es_hazard_boost,
                enhanced.es_object_boost,
                top_k=top_k,
            ),
            "ES boost search",
        )
        milvus_task = _safe_retrieve(
            self.milvus_retriever.search(enhanced.milvus_enhanced_query),
            "Milvus search",
        )

        # Limit each source to top_k before fusion to prevent one source dominating
        neo4j_results, es_results, milvus_results = await asyncio.gather(
            neo4j_task, es_task, milvus_task
        )

        # Limit each source to a fraction of top_k for balanced fusion
        max_per_source = max(3, top_k // 3)
        neo4j_results = neo4j_results[:max_per_source]
        es_results = es_results[:max_per_source]
        milvus_results = milvus_results[:max_per_source]

        # 当用户查询为空时，使用多模态摘要作为重排序 query
        rerank_query = query if query.strip() else context.summary

        fused = self.rrf_fusion.merge_with_multimodal_weights(
            [es_results, milvus_results, neo4j_results],
            sources=["es", "milvus", "neo4j"],
            multimodal_boost=1.2,
        )

        try:
            reranked = await asyncio.wait_for(
                asyncio.to_thread(self.bge_reranker.rerank_sync, rerank_query, fused[:top_k]),
                timeout=RERANK_TIMEOUT,
            )
        except asyncio.TimeoutError:
            logger.warning("BGE Reranker timeout in multimodal_retrieve, falling back")
            reranked = sorted(fused[:DEFAULT_RERANK_TOP_K], key=lambda d: d.score, reverse=True)
        except Exception as e:
            logger.error(f"Reranker failed in multimodal_retrieve: {e}")
            reranked = sorted(fused[:DEFAULT_RERANK_TOP_K], key=lambda d: d.score, reverse=True)

        return reranked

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
