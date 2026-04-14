# python/tests/rag/test_neo4j_retriever.py
"""Neo4j 图谱检索器测试"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from ai_service.rag.retrievers.neo4j_retriever import Neo4jRetriever
from ai_service.rag.retrievers.base import Document


class MockResult:
    """模拟异步查询结果"""
    def __init__(self, records):
        self.records = records
        self._index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._index >= len(self.records):
            raise StopAsyncIteration
        record = self.records[self._index]
        self._index += 1
        return record


class MockSession:
    """模拟异步 Session 上下文管理器"""
    def __init__(self, records):
        self.records = records

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    async def run(self, cypher_query, **kwargs):
        """模拟 run 方法返回结果"""
        return MockResult(self.records)


async def mock_get_driver(driver):
    """Mock _get_driver 返回指定的 driver"""
    return driver


@pytest.mark.asyncio
async def test_neo4j_search_returns_entities():
    """测试 Neo4j 图谱检索返回实体"""
    mock_records = [
        {"id": "entity-1", "content": "消防安全管理规定", "score": 1.0}
    ]

    mock_session = MockSession(mock_records)
    mock_driver = MagicMock()
    mock_driver.session = MagicMock(return_value=mock_session)
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever("bolt://localhost:7687")
    retriever.driver = mock_driver

    results = await retriever.search("消防安全", top_k=5)
    assert len(results) == 1
    assert results[0].content == "消防安全管理规定"
    assert results[0].source == "neo4j"


@pytest.mark.asyncio
async def test_neo4j_search_empty_results():
    """测试 Neo4j 图谱检索空结果"""
    mock_session = MockSession([])
    mock_driver = MagicMock()
    mock_driver.session = MagicMock(return_value=mock_session)
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever("bolt://localhost:7687")
    retriever.driver = mock_driver

    results = await retriever.search("不存在的实体", top_k=5)
    assert len(results) == 0


@pytest.mark.asyncio
async def test_neo4j_search_top_k_validation():
    """测试 top_k 验证"""
    retriever = Neo4jRetriever("bolt://localhost:7687")

    with pytest.raises(ValueError, match="top_k"):
        await retriever.search("query", top_k=0)

    with pytest.raises(ValueError, match="top_k"):
        await retriever.search("query", top_k=-1)


@pytest.mark.asyncio
async def test_neo4j_search_connection_failure():
    """测试 Neo4j 连接失败处理"""
    from neo4j.exceptions import ServiceUnavailable

    mock_driver = MagicMock()
    mock_driver.session = MagicMock(side_effect=ServiceUnavailable("Connection refused"))
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever("bolt://localhost:7687")
    retriever.driver = mock_driver

    results = await retriever.search("消防安全", top_k=5)
    assert results == []


@pytest.mark.asyncio
async def test_neo4j_search_cypher_error():
    """测试 Cypher 查询错误处理"""
    from neo4j.exceptions import Neo4jError

    mock_session = MockSession([])
    mock_session.run = AsyncMock(side_effect=Neo4jError("Invalid Cypher syntax"))
    mock_driver = MagicMock()
    mock_driver.session = MagicMock(return_value=mock_session)
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever("bolt://localhost:7687")
    retriever.driver = mock_driver

    results = await retriever.search("消防安全", top_k=5)
    assert results == []


@pytest.mark.asyncio
async def test_neo4j_retriever_context_manager():
    """测试异步上下文管理器"""
    retriever = Neo4jRetriever("bolt://localhost:7687")

    mock_driver = MagicMock()
    mock_driver.close = AsyncMock()
    retriever.driver = mock_driver

    async with retriever:
        pass

    mock_driver.close.assert_called_once()


@pytest.mark.asyncio
async def test_neo4j_search_multiple_results():
    """测试 Neo4j 图谱检索多个结果"""
    mock_records = [
        {"id": "entity-1", "content": "消防安全管理规定", "score": 0.95},
        {"id": "entity-2", "content": "安全生产责任制", "score": 0.85},
        {"id": "entity-3", "content": "应急预案管理", "score": 0.75},
    ]

    mock_session = MockSession(mock_records)
    mock_driver = MagicMock()
    mock_driver.session = MagicMock(return_value=mock_session)
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever("bolt://localhost:7687")
    retriever.driver = mock_driver

    results = await retriever.search("安全管理", top_k=10)
    assert len(results) == 3
    assert results[0].id == "entity-1"
    assert results[1].id == "entity-2"
    assert results[2].id == "entity-3"


@pytest.mark.asyncio
async def test_neo4j_search_missing_content_field():
    """测试缺失 content 字段的处理"""
    mock_records = [
        {"id": "entity-1", "score": 1.0},  # 缺失 content 字段
        {"id": "entity-2", "content": "", "score": 0.8},  # content 为空
    ]

    mock_session = MockSession(mock_records)
    mock_driver = MagicMock()
    mock_driver.session = MagicMock(return_value=mock_session)
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever("bolt://localhost:7687")
    retriever.driver = mock_driver

    results = await retriever.search("测试", top_k=5)
    assert len(results) == 2
    assert results[0].content == ""
    assert results[1].content == ""


@pytest.mark.asyncio
async def test_neo4j_close_method():
    """测试 close 方法"""
    retriever = Neo4jRetriever("bolt://localhost:7687")

    mock_driver = MagicMock()
    mock_driver.close = AsyncMock()
    retriever.driver = mock_driver

    await retriever.close()

    mock_driver.close.assert_called_once()


@pytest.mark.asyncio
async def test_neo4j_search_default_params():
    """测试默认参数"""
    mock_records = [
        {"id": "entity-1", "content": "测试内容", "score": 1.0}
    ]

    mock_session = MockSession(mock_records)
    mock_driver = MagicMock()
    mock_driver.session = MagicMock(return_value=mock_session)
    mock_driver.close = AsyncMock()

    retriever = Neo4jRetriever(
        uri="bolt://localhost:7687",
        database="neo4j"
    )
    retriever.driver = mock_driver

    results = await retriever.search("测试")
    assert len(results) == 1
