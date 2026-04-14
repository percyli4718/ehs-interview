# python/ai_service/rag/retrievers/neo4j_retriever.py
"""
Neo4j 图谱检索器
基于 Cypher 查询的知识图谱实体检索
"""
import logging
from typing import Optional

from neo4j import AsyncGraphDatabase
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from .base import BaseRetriever, Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_DATABASE = "neo4j"
DEFAULT_TOP_K = 50
DEFAULT_CYPHER_QUERY = """
MATCH (e:Entity)
WHERE e.name CONTAINS $query OR e.description CONTAINS $query
RETURN e.id AS id, e.description AS content, 1.0 AS score
LIMIT $limit
"""
QUERY_TIMEOUT = 30  # 秒


class Neo4jRetriever(BaseRetriever):
    """
    Neo4j 图谱检索器

    通过 Cypher 查询知识图谱中的实体节点，
    支持实体名称和描述的模糊匹配。
    """

    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        database: str = DEFAULT_DATABASE,
        cypher_query: str = DEFAULT_CYPHER_QUERY,
    ):
        self.uri = uri
        self.database = database
        self.cypher_query = cypher_query
        self.driver: Optional[AsyncGraphDatabase.driver] = None
        # TODO: 从环境变量读取认证信息
        self._auth = ("neo4j", "ehs123456")

    async def _get_driver(self) -> AsyncGraphDatabase.driver:
        """懒加载 Neo4j 驱动"""
        if self.driver is None:
            logger.info(f"Connecting to Neo4j: {self.uri}")
            self.driver = AsyncGraphDatabase.driver(self.uri, auth=self._auth)
        return self.driver

    async def search(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """
        执行图谱检索

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量

        Returns:
            实体文档列表

        Raises:
            ValueError: top_k <= 0 时抛出
        """
        # 输入验证
        if top_k <= 0:
            raise ValueError(f"top_k 必须大于 0，当前值：{top_k}")

        try:
            driver = await self._get_driver()

            async with driver.session(database=self.database) as session:
                result = await session.run(
                    self.cypher_query,
                    query=query,
                    limit=top_k,
                    timeout=QUERY_TIMEOUT,
                )

                return [
                    Document(
                        id=record["id"],
                        content=record.get("content", ""),
                        score=record.get("score", 1.0),
                        source="neo4j",
                    )
                    async for record in result
                ]

        except (ServiceUnavailable, Neo4jError) as e:
            logger.error(f"Neo4j search failed: {e}")
            return []

    async def close(self):
        """关闭连接"""
        if self.driver:
            await self.driver.close()

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self._get_driver()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close()
