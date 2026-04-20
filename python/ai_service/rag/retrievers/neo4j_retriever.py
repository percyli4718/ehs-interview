# python/ai_service/rag/retrievers/neo4j_retriever.py
"""Neo4j 图谱检索器模块 - 基于 Cypher 查询的知识图谱实体检索。"""
from __future__ import annotations

import logging
import os
import time
from typing import List, Optional

from neo4j import AsyncGraphDatabase
from neo4j.exceptions import Neo4jError, ServiceUnavailable

from .base import BaseRetriever, Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_DATABASE: str = "neo4j"
DEFAULT_TOP_K: int = 50
# 支持所有实体标签的通用查询
DEFAULT_CYPHER_QUERY: str = """
MATCH (e)
WHERE
    e.name CONTAINS $search_query OR
    e.description CONTAINS $search_query OR
    e.id CONTAINS $search_query
RETURN
    COALESCE(e.id, e.name) AS id,
    COALESCE(e.description, e.name) AS content,
    1.0 AS score
LIMIT $limit
"""
QUERY_TIMEOUT: int = 10  # 秒
DEFAULT_URI: str = "bolt://neo4j:7687"


class Neo4jRetriever(BaseRetriever):
    """Neo4j 图谱检索器。

    通过 Cypher 查询知识图谱中的实体节点，
    支持实体名称和描述的模糊匹配。

    Attributes:
        uri: Neo4j 服务 URI
        database: 数据库名称
        cypher_query: Cypher 查询模板

    Example:
        >>> async with Neo4jRetriever("bolt://neo4j:7687") as retriever:
        ...     results = await retriever.search("安全责任人", top_k=10)
    """

    HAZARD_CYPHER_QUERY: str = """
UNWIND $hazards AS hazard_name
MATCH (h:Hazard)
WHERE toLower(h.name) = toLower(hazard_name)
CALL {
    WITH h
    OPTIONAL MATCH (h)-[r:MITIGATES|DETECTS|PROTECTS_AGAINST|HAS_RISK|EVACUATES_TO|LEADS_TO|RESPONDS_TO|MANAGES*1..3]-(n)
    RETURN collect(DISTINCT n) AS related_nodes
}
WITH h, related_nodes
UNWIND related_nodes AS n
RETURN DISTINCT
    COALESCE(n.id, n.name) AS id,
    COALESCE(n.description, n.name) AS content,
    1.0 AS score
"""

    def __init__(
        self,
        uri: str = DEFAULT_URI,
        database: str = DEFAULT_DATABASE,
        cypher_query: str = DEFAULT_CYPHER_QUERY,
    ) -> None:
        """初始化 Neo4j 图谱检索器。

        Args:
            uri: Neo4j 服务 URI，默认 "bolt://neo4j:7687"
            database: 数据库名称，默认 "neo4j"
            cypher_query: Cypher 查询模板
        """
        self.uri = uri
        self.database = database
        self.cypher_query = cypher_query
        self._driver: Optional[AsyncGraphDatabase.driver] = None
        # 从环境变量读取认证信息，默认值仅用于本地开发
        self._auth: tuple[str, str] = (
            os.getenv("NEO4J_USERNAME", "neo4j"),
            os.getenv("NEO4J_PASSWORD", "ehs123456")
        )

    async def _get_driver(self) -> AsyncGraphDatabase.driver:
        """懒加载 Neo4j 驱动。

        Returns:
            AsyncGraphDatabase.driver 实例
        """
        if self._driver is None:
            logger.info(f"Connecting to Neo4j: {self.uri}")
            self._driver = AsyncGraphDatabase.driver(self.uri, auth=self._auth)
        return self._driver

    async def search(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """执行图谱检索。

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量

        Returns:
            实体文档列表

        Raises:
            ValueError: top_k <= 0 时抛出
        """
        # 输入验证
        validated_top_k = self._validate_top_k(top_k)
        start_time = time.time()

        try:
            driver = await self._get_driver()

            async with driver.session(database=self.database) as session:
                result = await session.run(
                    self.cypher_query,
                    search_query=query,
                    limit=validated_top_k,
                    timeout_=60,  # 60 秒超时
                )

                documents = [
                    Document(
                        id=record["id"],
                        content=record.get("content", ""),
                        score=record.get("score", 1.0),
                        source="neo4j",
                    )
                    async for record in result
                ]

                self._log_search(query, validated_top_k, start_time)
                return documents

        except (ServiceUnavailable, Neo4jError) as e:
            logger.error(f"Neo4j search failed: {e}")
            return []

    async def search_hazards(
        self,
        hazards: List[str],
        depth: int = 3,
    ) -> list[Document]:
        """对每个检测到的 hazard 执行 Neo4j 图谱遍历查询。

        Args:
            hazards: hazard 名称列表
            depth: 图谱遍历深度（1-3 跳）

        Returns:
            图谱关联的实体文档列表
        """
        if not hazards:
            return []

        hazards = list(dict.fromkeys(hazards))
        start_time = time.time()

        try:
            driver = await self._get_driver()

            async with driver.session(database=self.database) as session:
                result = await session.run(
                    self.HAZARD_CYPHER_QUERY,
                    hazards=hazards,
                    depth=depth,
                    timeout_=60,
                )

                documents = [
                    Document(
                        id=record["id"],
                        content=record.get("content", ""),
                        score=record.get("score", 1.0),
                        source="neo4j",
                    )
                    async for record in result
                ]

                logger.info(
                    f"Neo4j hazard search: {hazards} -> {len(documents)} entities "
                    f"in {time.time() - start_time:.3f}s"
                )
                return documents

        except (ServiceUnavailable, Neo4jError) as e:
            logger.error(f"Neo4j hazard search failed: {e}")
            return []

    async def close(self) -> None:
        """关闭连接。"""
        if self._driver:
            logger.info("Closing Neo4j connection")
            await self._driver.close()
            self._driver = None

    async def __aenter__(self) -> Neo4jRetriever:
        """异步上下文管理器入口。

        Returns:
            Neo4jRetriever 实例
        """
        await self._get_driver()
        return self

    async def __aexit__(self, exc_type: type, exc_val: Exception, exc_tb: object) -> None:
        """异步上下文管理器出口。

        Args:
            exc_type: 异常类型
            exc_val: 异常值
            exc_tb: 异常回溯
        """
        await self.close()
