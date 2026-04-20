# python/ai_service/rag/retrievers/milvus_retriever.py
"""Milvus 向量检索器模块 - 集成 BGE-large-zh-v1.5 嵌入模型。"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer

from .base import BaseRetriever, Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_COLLECTION: str = "ehs_vectors"
DEFAULT_TOP_K: int = 50
DEFAULT_EMBEDDING_MODEL: str = "BAAI/bge-large-zh-v1.5"
DEFAULT_EMBEDDING_DIMENSION: int = 1024
SEARCH_TIMEOUT: int = 30  # 秒
DEFAULT_MILVUS_URI: str = "http://milvus:19530"


class MilvusRetriever(BaseRetriever):
    """Milvus 向量检索器（支持中文语义搜索）。

    使用 BGE-large-zh-v1.5 模型将查询转换为 1024 维向量，
    在 Milvus 中进行近似最近邻搜索 (ANN)。

    Attributes:
        milvus_uri: Milvus 服务 URI
        collection: 集合名称
        embedding_model_name: 嵌入模型名称

    Example:
        >>> async with MilvusRetriever("http://milvus:19530") as retriever:
        ...     results = await retriever.search("消防安全规范", top_k=10)
    """

    def __init__(
        self,
        milvus_uri: str = DEFAULT_MILVUS_URI,
        collection: str = DEFAULT_COLLECTION,
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
    ) -> None:
        """初始化 Milvus 向量检索器。

        Args:
            milvus_uri: Milvus 服务 URI，默认 "http://milvus:19530"
            collection: 集合名称，默认 "ehs_vectors"
            embedding_model: 嵌入模型名称，默认 "BAAI/bge-large-zh-v1.5"
        """
        self.milvus_uri = milvus_uri
        self.collection = collection
        self.embedding_model_name = embedding_model
        self._client: Optional[MilvusClient] = None
        self._model: Optional[SentenceTransformer] = None

    def _get_client(self) -> MilvusClient:
        """懒加载 Milvus 客户端。

        Returns:
            MilvusClient 实例
        """
        if self._client is None:
            logger.info(f"Connecting to Milvus: {self.milvus_uri}")
            self._client = MilvusClient(uri=self.milvus_uri)
        return self._client

    def _get_model(self) -> SentenceTransformer:
        """懒加载嵌入模型。

        Returns:
            SentenceTransformer 模型实例
        """
        if self._model is None:
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self._model = SentenceTransformer(self.embedding_model_name)
        return self._model

    async def search(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """执行向量检索。

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量

        Returns:
            文档列表，按相似度降序排列

        Raises:
            ValueError: top_k <= 0 时抛出
        """
        # 输入验证
        validated_top_k = self._validate_top_k(top_k)
        start_time = time.time()

        try:
            # 生成查询向量（模型推理，CPU 密集但非 IO 阻塞）
            model = self._get_model()
            query_embedding = model.encode(query, normalize_embeddings=True)

            # MilvusClient 是同步的，用 to_thread 避免阻塞事件循环
            client = await asyncio.to_thread(self._get_client)
            results = await asyncio.to_thread(
                client.search,
                collection_name=self.collection,
                data=[query_embedding],
                limit=validated_top_k,
                output_fields=["doc_id", "content"],
                timeout=10,
            )

            # 转换为 Document 对象
            documents = [
                Document(
                    id=r.get("doc_id", str(r.get("id", ""))),
                    content=r.get("entity", {}).get("content", ""),
                    score=r.get("score", 0.0),
                    source="milvus",
                )
                for r in results[0]
            ]

            self._log_search(query, validated_top_k, start_time)
            return documents

        except Exception as e:
            logger.error(f"Milvus search failed: {e}")
            raise

    def close(self) -> None:
        """关闭连接。"""
        if self._client:
            logger.info("Closing Milvus connection")
            self._client.close()
            self._client = None

    async def __aenter__(self) -> MilvusRetriever:
        """异步上下文管理器入口。

        Returns:
            MilvusRetriever 实例
        """
        return self

    async def __aexit__(self, exc_type: type, exc_val: Exception, exc_tb: object) -> None:
        """异步上下文管理器出口。

        Args:
            exc_type: 异常类型
            exc_val: 异常值
            exc_tb: 异常回溯
        """
        self.close()
