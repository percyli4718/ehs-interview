# python/ai_service/rag/reranker/bge_reranker.py
"""BGE Reranker 重排序模型 - 对检索结果进行精排序。"""
from __future__ import annotations

import logging
from typing import List, Optional

from sentence_transformers import CrossEncoder

from ai_service.rag.retrievers.base import Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_RERANK_MODEL: str = "BAAI/bge-reranker-large"
DEFAULT_TOP_K: int = 10
RERANK_TIMEOUT: int = 30  # 秒


class BGEReranker:
    """BGE Reranker 重排序模型。

    使用 CrossEncoder 对查询 - 文档对进行精细评分，
    提高检索结果的相关性。

    Attributes:
        model_name: 重排序模型名称

    Example:
        >>> reranker = BGEReranker()
        >>> reranked = await reranker.rerank("消防安全", documents, top_k=10)
    """

    def __init__(self, model_name: str = DEFAULT_RERANK_MODEL) -> None:
        """初始化 BGE Reranker。

        Args:
            model_name: 模型名称，默认 "BAAI/bge-reranker-large"
        """
        self.model_name = model_name
        self._model: Optional[CrossEncoder] = None

    def warmup(self) -> None:
        """预热加载模型，避免首次请求时长时间等待。"""
        logger.info(f"Warming up reranker model: {self.model_name}")
        self._get_model()
        logger.info(f"Reranker model loaded: {self.model_name}")

    def _get_model(self) -> CrossEncoder:
        """懒加载模型。

        Returns:
            CrossEncoder 模型实例
        """
        if self._model is None:
            logger.info(f"Loading reranker model: {self.model_name}")
            self._model = CrossEncoder(self.model_name)
        return self._model

    def rerank_sync(
        self,
        query: str,
        documents: List[Document],
        top_k: int = DEFAULT_TOP_K,
    ) -> List[Document]:
        """同步版本的对文档进行重排序（用于 asyncio.to_thread 调用）。"""
        if not documents:
            return []

        if top_k <= 0:
            raise ValueError(f"top_k must be positive, got {top_k}")

        try:
            model = self._get_model()
            pairs = [(query, doc.content) for doc in documents]
            scores = model.predict(pairs)
            ranked_docs = sorted(
                zip(documents, scores),
                key=lambda x: x[1],
                reverse=True,
            )
            return [
                Document(
                    id=doc.id,
                    content=doc.content,
                    score=float(score),
                    source=doc.source,
                )
                for doc, score in ranked_docs[:top_k]
            ]
        except Exception as e:
            logger.error(f"Rerank failed: {e}")
            return sorted(documents, key=lambda d: d.score, reverse=True)[:top_k]

    async def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: int = DEFAULT_TOP_K,
    ) -> List[Document]:
        """对文档进行重排序。

        Args:
            query: 查询文本
            documents: 待排序的文档列表
            top_k: 返回前 K 个文档

        Returns:
            重排序后的文档列表

        Raises:
            ValueError: 当 top_k <= 0 时抛出
        """
        return self.rerank_sync(query, documents, top_k)
