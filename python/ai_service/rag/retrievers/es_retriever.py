# python/ai_service/rag/retrievers/es_retriever.py
from typing import Optional

from elasticsearch import AsyncElasticsearch, ConnectionError, ConnectionTimeout

from .base import BaseRetriever, Document

# 魔法值配置化
DEFAULT_TITLE_BOOST = "title^2"
DEFAULT_CONTENT_FIELD = "content"
DEFAULT_QUERY_TYPE = "best_fields"
DEFAULT_INDEX = "ehs_documents"
DEFAULT_TOP_K = 50


class ESRetriever(BaseRetriever):
    """Elasticsearch BM25 检索器"""

    def __init__(
        self,
        es_url: str,
        index: str = DEFAULT_INDEX,
        title_boost: str = DEFAULT_TITLE_BOOST,
        query_type: str = DEFAULT_QUERY_TYPE,
    ):
        self.es_url = es_url
        self.index = index
        self.title_boost = title_boost
        self.query_type = query_type
        self.client: Optional[AsyncElasticsearch] = None

    async def _get_client(self) -> AsyncElasticsearch:
        """懒加载 Elasticsearch 客户端"""
        if self.client is None:
            self.client = AsyncElasticsearch(self.es_url)
        return self.client

    async def close(self):
        """关闭 Elasticsearch 连接"""
        if self.client:
            await self.client.close()
            self.client = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self._get_client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()

    async def search(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """
        检索文档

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
        if top_k <= 0:
            raise ValueError(f"top_k 必须大于 0，当前值：{top_k}")

        try:
            client = await self._get_client()
            response = await client.search(
                index=self.index,
                query={
                    "multi_match": {
                        "query": query,
                        "fields": [self.title_boost, DEFAULT_CONTENT_FIELD],
                        "type": self.query_type
                    }
                },
                size=top_k
            )
        except (ConnectionError, ConnectionTimeout) as e:
            raise
        except Exception as e:
            raise ConnectionError(f"Elasticsearch 请求失败：{str(e)}")

        # 安全访问字段，处理缺失 content 的情况
        return [
            Document(
                id=hit.get("_id", ""),
                content=hit.get("_source", {}).get(DEFAULT_CONTENT_FIELD, ""),
                score=hit.get("_score", 0.0),
                source="es"
            )
            for hit in response.get("hits", {}).get("hits", [])
        ]
