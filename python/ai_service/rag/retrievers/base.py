# python/ai_service/rag/retrievers/base.py
"""RAG 检索器模块 - 定义检索器基类和文档数据结构。"""
from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol

logger = logging.getLogger(__name__)


@dataclass
class Document:
    """检索文档数据类。

    Attributes:
        id: 文档唯一标识符
        content: 文档内容
        score: 相关性分数
        source: 来源标识 ("es", "milvus", "neo4j" 等)

    Example:
        >>> doc = Document(id="doc1", content="安全规范", score=0.95, source="es")
        >>> print(doc.id)
        'doc1'
    """
    id: str
    content: str
    score: float
    source: str  # "es", "milvus", "neo4j"


class BaseRetriever(ABC):
    """检索器抽象基类。

    定义检索器的通用接口和共用方法。所有检索器必须实现
    async search() 方法。

    Attributes:
        MAX_TOP_K: 最大返回结果数量

    Example:
        >>> class MyRetriever(BaseRetriever):
        ...     async def search(self, query: str, top_k: int = 50) -> list[Document]:
        ...         # 实现检索逻辑
        ...         return [Document(id="1", content="result", score=1.0, source="custom")]
    """

    MAX_TOP_K: int = 1000  # 子类可覆盖

    def _validate_top_k(self, top_k: int) -> int:
        """验证 top_k 参数。

        Args:
            top_k: 返回结果数量

        Returns:
            验证后的 top_k 值（不超过 MAX_TOP_K）

        Raises:
            ValueError: 当 top_k <= 0 时抛出

        Example:
            >>> retriever = BaseRetriever()
            >>> retriever._validate_top_k(10)
            10
            >>> retriever._validate_top_k(2000)  # 超过 MAX_TOP_K
            1000
        """
        if top_k <= 0:
            raise ValueError(f"top_k must be positive, got {top_k}")
        return min(top_k, self.MAX_TOP_K)

    def _log_search(self, query: str, top_k: int, start_time: float) -> None:
        """记录搜索日志。

        Args:
            query: 搜索查询
            top_k: 返回结果数量
            start_time: 搜索开始时间（time.time() 返回值）

        Example:
            >>> import time
            >>> retriever = BaseRetriever()
            >>> retriever._log_search("test query", 10, time.time() - 0.5)
        """
        duration = time.time() - start_time
        logger.debug(f"Search '{query}' returned {top_k} results in {duration:.3f}s")

    @abstractmethod
    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        """执行检索（抽象方法）。

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量，默认 50

        Returns:
            文档列表，按相关性降序排列

        Raises:
            ValueError: 当 top_k <= 0 时抛出
        """
        pass
