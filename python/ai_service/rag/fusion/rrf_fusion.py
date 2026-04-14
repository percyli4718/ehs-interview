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

        # 计算每个文档的 RRF 得分
        for result_list in non_empty_lists:
            for rank, doc in enumerate(result_list, 1):
                scores[doc.id] += 1.0 / (self.k + rank)
                doc_map[doc.id] = doc

        # 按得分降序排序
        sorted_doc_ids: List[tuple[str, float]] = sorted(
            scores.items(), key=lambda x: x[1], reverse=True
        )

        return [doc_map[doc_id] for doc_id, _ in sorted_doc_ids]
