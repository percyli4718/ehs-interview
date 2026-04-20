# python/ai_service/rag/fusion/rrf_fusion.py
"""Reciprocal Rank Fusion (RRF) 融合算法 - 合并多个检索源的结果。"""
from __future__ import annotations

import logging
from collections import defaultdict
from typing import Dict, List

from ai_service.rag.retrievers.base import Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_K: int = 60


class RRFusion:
    """倒数排名融合 (Reciprocal Rank Fusion)。

    公式：score = Σ 1 / (k + rank)
    其中 k 是常量（默认 60），rank 是文档在每个结果列表中的排名。

    Attributes:
        k: 平滑常量，防止排名靠前的文档得分过高

    Example:
        >>> fusion = RRFusion(k=60)
        >>> merged = fusion.merge([results1, results2, results3])
    """

    def __init__(self, k: int = DEFAULT_K) -> None:
        """初始化 RRF 融合器。

        Args:
            k: 平滑常量，默认 60

        Raises:
            ValueError: 当 k <= 0 时抛出
        """
        if k <= 0:
            raise ValueError(f"k must be positive, got {k}")
        self.k = k

    def merge(self, result_lists: List[List[Document]]) -> List[Document]:
        """融合多个检索结果列表。

        Args:
            result_lists: 多个检索源的结果列表

        Returns:
            融合后的文档列表，按 RRF 得分降序排列

        Example:
            >>> fusion = RRFusion()
            >>> merged = fusion.merge([
            ...     [Document(id="1", content="A", score=1.0, source="es")],
            ...     [Document(id="2", content="B", score=1.0, source="milvus")]
            ... ])
        """
        if not result_lists:
            return []

        # 过滤空列表
        non_empty_lists: List[List[Document]] = [rl for rl in result_lists if rl]
        if not non_empty_lists:
            return []

        scores: Dict[str, float] = defaultdict(float)
        doc_map: Dict[str, Document] = {}

        # Calculate RRF scores for each document
        for list_idx, result_list in enumerate(non_empty_lists):
            for rank, doc in enumerate(result_list, 1):
                # Add source prefix to avoid ID collision between retrievers
                source = doc.source if doc.source else f"source_{list_idx}"
                fused_id = f"{source}:{doc.id}"
                scores[fused_id] += 1.0 / (self.k + rank)
                doc_map[fused_id] = Document(
                    id=doc.id, content=doc.content, score=0.0, source=source
                )

        # 按得分降序排序
        sorted_doc_ids: List[tuple[str, float]] = sorted(
            scores.items(), key=lambda x: x[1], reverse=True
        )

        # 恢复 RRF 分数到文档对象
        for fused_id, rrf_score in sorted_doc_ids:
            doc_map[fused_id] = Document(
                id=doc_map[fused_id].id,
                content=doc_map[fused_id].content,
                score=round(rrf_score, 4),
                source=doc_map[fused_id].source,
            )

        return [doc_map[doc_id] for doc_id, _ in sorted_doc_ids]

    def merge_with_multimodal_weights(
        self,
        result_lists: List[List[Document]],
        sources: List[str],
        multimodal_boost: float = 2.0,
    ) -> List[Document]:
        """融合多路检索结果，Neo4j 来源的文档获得额外权重。

        Args:
            result_lists: 各检索源的结果列表
            sources: 来源标识列表，顺序与 result_lists 对应
            multimodal_boost: Neo4j 来源的 RRF 分数加成系数

        Returns:
            融合后的文档列表
        """
        if not result_lists:
            return []

        non_empty_lists = [rl for rl in result_lists if rl]
        if not non_empty_lists:
            return []

        if len(sources) != len(result_lists):
            return self.merge(result_lists)

        scores: Dict[str, float] = defaultdict(float)
        doc_map: Dict[str, Document] = {}

        for result_list, source in zip(result_lists, sources):
            if not result_list:
                continue
            for rank, doc in enumerate(result_list, 1):
                rrf_score = 1.0 / (self.k + rank)
                if source == "neo4j":
                    rrf_score *= multimodal_boost
                # Add source prefix to avoid ID collision between retrievers
                fused_id = f"{source}:{doc.id}"
                scores[fused_id] += rrf_score
                # Keep original doc but ensure source is correct
                doc_copy = Document(id=doc.id, content=doc.content, score=0.0, source=source)
                doc_map[fused_id] = doc_copy

        sorted_doc_ids = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        # Restore RRF scores to documents
        for fused_id, rrf_score in sorted_doc_ids:
            doc_map[fused_id] = Document(
                id=doc_map[fused_id].id,
                content=doc_map[fused_id].content,
                score=round(rrf_score, 4),
                source=doc_map[fused_id].source,
            )

        return [doc_map[doc_id] for doc_id, _ in sorted_doc_ids]
