# python/ai_service/rag/retrievers/es_retriever.py
"""Elasticsearch BM25 检索器模块。"""
from __future__ import annotations

import logging
import time
from typing import List, Optional

from elasticsearch import AsyncElasticsearch, ConnectionError, ConnectionTimeout

from .base import BaseRetriever, Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_TITLE_BOOST: str = "title^2"
DEFAULT_CONTENT_FIELD: str = "content"
DEFAULT_QUERY_TYPE: str = "best_fields"
DEFAULT_INDEX: str = "ehs_documents"
DEFAULT_TOP_K: int = 50


class ESRetriever(BaseRetriever):
    """Elasticsearch BM25 检索器。

    使用 Elasticsearch 的 multi_match 查询进行全文检索，
    支持标题加权（title^2）和相关性评分。

    Attributes:
        es_url: Elasticsearch 服务 URL
        index: 索引名称
        title_boost: 标题字段加权配置
        query_type: 查询类型

    Example:
        >>> async with ESRetriever("http://elasticsearch:9200") as retriever:
        ...     results = await retriever.search("消防安全", top_k=10)
    """

    def __init__(
        self,
        es_url: str,
        index: str = DEFAULT_INDEX,
        title_boost: str = DEFAULT_TITLE_BOOST,
        query_type: str = DEFAULT_QUERY_TYPE,
    ) -> None:
        """初始化 Elasticsearch 检索器。

        Args:
            es_url: Elasticsearch 服务 URL
            index: 索引名称，默认 "ehs_documents"
            title_boost: 标题字段加权，默认 "title^2"
            query_type: 查询类型，默认 "best_fields"
        """
        self.es_url = es_url
        self.index = index
        self.title_boost = title_boost
        self.query_type = query_type
        self._client: Optional[AsyncElasticsearch] = None

    async def _get_client(self) -> AsyncElasticsearch:
        """懒加载 Elasticsearch 客户端。

        Returns:
            AsyncElasticsearch 客户端实例
        """
        if self._client is None:
            logger.info(f"Connecting to Elasticsearch: {self.es_url}")
            self._client = AsyncElasticsearch(
                self.es_url,
                request_timeout=15,
                retry_on_timeout=True,
                max_retries=2,
            )
        return self._client

    async def close(self) -> None:
        """关闭 Elasticsearch 连接。"""
        if self._client:
            logger.info("Closing Elasticsearch connection")
            await self._client.close()
            self._client = None

    async def __aenter__(self) -> ESRetriever:
        """异步上下文管理器入口。

        Returns:
            ESRetriever 实例
        """
        await self._get_client()
        return self

    async def __aexit__(self, exc_type: type, exc_val: Exception, exc_tb: object) -> None:
        """异步上下文管理器出口。

        Args:
            exc_type: 异常类型
            exc_val: 异常值
            exc_tb: 异常回溯
        """
        await self.close()

    async def search(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """检索文档。

        Args:
            query: 搜索查询
            top_k: 返回结果数量，必须大于 0

        Returns:
            文档列表

        Raises:
            ValueError: top_k <= 0 时抛出
            ConnectionError: Elasticsearch 连接失败
            TimeoutError: 请求超时
        """
        # 输入验证
        validated_top_k = self._validate_top_k(top_k)
        start_time = time.time()

        try:
            client = await self._get_client()
            response = await client.search(
                index=self.index,
                query={
                    "multi_match": {
                        "query": query,
                        "fields": [self.title_boost, DEFAULT_CONTENT_FIELD],
                        "type": self.query_type,
                    },
                },
                size=validated_top_k,
            )
        except (ConnectionError, ConnectionTimeout) as e:
            logger.error(f"Elasticsearch connection error: {e}")
            raise
        except Exception as e:
            logger.error(f"Elasticsearch search error: {e}")
            raise ConnectionError(f"Elasticsearch 请求失败：{str(e)}")
        finally:
            self._log_search(query, validated_top_k, start_time)

        # 安全访问字段，处理缺失 content 的情况
        return [
            Document(
                id=hit.get("_id", ""),
                content=hit.get("_source", {}).get(DEFAULT_CONTENT_FIELD, ""),
                score=hit.get("_score", 0.0),
                source="es",
            )
            for hit in response.get("hits", {}).get("hits", [])
        ]

    async def search_with_boost(
        self,
        user_query: str,
        hazard_terms: List[str],
        object_terms: List[str],
        hazard_boost: float = 2.0,
        object_boost: float = 1.5,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[Document]:
        """带加权 boost 的 ES bool 查询。

        Args:
            user_query: 原始用户查询
            hazard_terms: hazard 关键词（boost 更高）
            object_terms: object 关键词
            hazard_boost: hazard boost 系数
            object_boost: object boost 系数
            top_k: 返回结果数量

        Returns:
            文档列表
        """
        validated_top_k = self._validate_top_k(top_k)
        start_time = time.time()

        should_clauses = []

        # 只有非空查询时才添加 user_query 子句
        if user_query.strip():
            should_clauses.append({
                "multi_match": {
                    "query": user_query,
                    "fields": [self.title_boost, DEFAULT_CONTENT_FIELD],
                    "type": self.query_type,
                }
            })

        if hazard_terms:
            should_clauses.append({
                "multi_match": {
                    "query": " ".join(hazard_terms),
                    "fields": [self.title_boost, DEFAULT_CONTENT_FIELD],
                    "type": self.query_type,
                    "boost": hazard_boost,
                }
            })

        if object_terms:
            should_clauses.append({
                "multi_match": {
                    "query": " ".join(object_terms),
                    "fields": [self.title_boost, DEFAULT_CONTENT_FIELD],
                    "type": self.query_type,
                    "boost": object_boost,
                }
            })

        # 如果没有任何 should 子句，返回空结果
        if not should_clauses:
            logger.warning("ES search_with_boost called with no query terms")
            return []

        query_body = {
            "bool": {
                "should": should_clauses,
                "minimum_should_match": 1,
            }
        }

        try:
            client = await self._get_client()
            response = await client.search(
                index=self.index,
                query=query_body,
                size=validated_top_k,
            )
        except (ConnectionError, ConnectionTimeout) as e:
            logger.error(f"Elasticsearch connection error in search_with_boost: {e}")
            raise
        except Exception as e:
            logger.error(f"Elasticsearch search_with_boost error: {e}")
            raise ConnectionError(f"Elasticsearch 请求失败：{str(e)}")
        finally:
            self._log_search(user_query, validated_top_k, start_time)

        return [
            Document(
                id=hit.get("_id", ""),
                content=hit.get("_source", {}).get(DEFAULT_CONTENT_FIELD, ""),
                score=hit.get("_score", 0.0),
                source="es",
            )
            for hit in response.get("hits", {}).get("hits", [])
        ]
