# tests/rag/test_es_retriever.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from elasticsearch import ConnectionError, ConnectionTimeout

from ai_service.rag.retrievers.es_retriever import ESRetriever
from ai_service.rag.retrievers.base import Document


@pytest.fixture
def mock_es_response():
    """模拟 ES 响应数据"""
    return {
        "hits": {
            "hits": [
                {
                    "_id": "doc1",
                    "_source": {"content": "消防安全知识", "title": "安全手册"},
                    "_score": 10.5
                },
                {
                    "_id": "doc2",
                    "_source": {"content": "应急预案流程", "title": "应急预案"},
                    "_score": 8.2
                }
            ]
        }
    }


@pytest.fixture
def mock_es_client(mock_es_response):
    """模拟 Elasticsearch 客户端"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=mock_es_response)
    mock_client.close = AsyncMock()
    return mock_client


@pytest.mark.asyncio
async def test_es_search_returns_documents(mock_es_client):
    """测试正常搜索返回文档"""
    with patch.object(ESRetriever, '_get_client', return_value=mock_es_client):
        retriever = ESRetriever("http://localhost:9200")
        results = await retriever.search("消防安全", top_k=5)

        assert len(results) == 2
        assert all(isinstance(doc, Document) for doc in results)
        assert results[0].id == "doc1"
        assert results[0].content == "消防安全知识"
        assert results[0].score == 10.5
        assert results[0].source == "es"


@pytest.mark.asyncio
async def test_es_search_empty_results():
    """测试空结果"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
    mock_client.close = AsyncMock()

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        retriever = ESRetriever("http://localhost:9200")
        results = await retriever.search("不存在的关键词", top_k=5)

        assert len(results) == 0
        assert isinstance(results, list)


@pytest.mark.asyncio
async def test_es_search_connection_error():
    """测试连接错误处理"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(side_effect=ConnectionError("连接失败"))
    mock_client.close = AsyncMock()

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        retriever = ESRetriever("http://localhost:9200")

        with pytest.raises(ConnectionError):
            await retriever.search("消防安全", top_k=5)


@pytest.mark.asyncio
async def test_es_search_timeout_error():
    """测试超时错误处理"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(side_effect=ConnectionTimeout("请求超时"))
    mock_client.close = AsyncMock()

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        retriever = ESRetriever("http://localhost:9200")

        with pytest.raises(ConnectionTimeout):
            await retriever.search("消防安全", top_k=5)


@pytest.mark.asyncio
async def test_es_search_top_k_validation():
    """测试 top_k 参数验证"""
    mock_client = AsyncMock()
    mock_client.close = AsyncMock()

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        retriever = ESRetriever("http://localhost:9200")

        # top_k = 0 应该抛出异常
        with pytest.raises(ValueError, match="top_k must be positive"):
            await retriever.search("消防安全", top_k=0)

        # top_k < 0 应该抛出异常
        with pytest.raises(ValueError, match="top_k must be positive"):
            await retriever.search("消防安全", top_k=-1)


@pytest.mark.asyncio
async def test_es_search_missing_content():
    """测试缺失 content 字段的处理"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value={
        "hits": {
            "hits": [
                {
                    "_id": "doc1",
                    "_source": {"title": "无内容文档"},  # 缺失 content 字段
                    "_score": 5.0
                },
                {
                    "_id": "doc2",
                    "_source": {},  # 空的 _source
                    "_score": 3.0
                }
            ]
        }
    })
    mock_client.close = AsyncMock()

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        retriever = ESRetriever("http://localhost:9200")
        results = await retriever.search("测试", top_k=5)

        assert len(results) == 2
        # 缺失 content 应该返回空字符串
        assert results[0].content == ""
        assert results[1].content == ""


@pytest.mark.asyncio
async def test_es_search_custom_config():
    """测试自定义配置参数"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
    mock_client.close = AsyncMock()

    retriever = ESRetriever(
        es_url="http://localhost:9200",
        index="custom_index",
        title_boost="title^3",
        query_type="phrase"
    )

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        await retriever.search("测试", top_k=5)

        # 验证配置被使用
        call_args = mock_client.search.call_args
        assert call_args[1]["index"] == "custom_index"
        assert call_args[1]["query"]["multi_match"]["fields"] == ["title^3", "content"]
        assert call_args[1]["query"]["multi_match"]["type"] == "phrase"


@pytest.mark.asyncio
async def test_es_close_method():
    """测试 close 方法"""
    mock_client = AsyncMock()
    mock_client.close = AsyncMock()

    retriever = ESRetriever("http://localhost:9200")
    retriever._client = mock_client

    # 调用 close
    await retriever.close()

    # 验证 client 被关闭
    assert retriever._client is None
    mock_client.close.assert_called_once()


@pytest.mark.asyncio
async def test_es_async_context_manager():
    """测试异步上下文管理器"""
    mock_response = {
        "hits": {
            "hits": [
                {
                    "_id": "doc1",
                    "_source": {"content": "消防安全知识", "title": "安全手册"},
                    "_score": 10.5
                },
                {
                    "_id": "doc2",
                    "_source": {"content": "应急预案流程", "title": "应急预案"},
                    "_score": 8.2
                }
            ]
        }
    }

    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value=mock_response)
    mock_client.close = AsyncMock()

    retriever = ESRetriever("http://localhost:9200")
    retriever._client = mock_client

    async with retriever as r:
        results = await r.search("消防安全", top_k=5)
        assert len(results) == 2

    # 退出上下文后 client 应该被关闭
    assert r._client is None
    mock_client.close.assert_called_once()


@pytest.mark.asyncio
async def test_es_search_missing_hits_key():
    """测试响应中缺失 hits 键的处理"""
    mock_client = AsyncMock()
    mock_client.search = AsyncMock(return_value={})  # 空响应
    mock_client.close = AsyncMock()

    with patch.object(ESRetriever, '_get_client', return_value=mock_client):
        retriever = ESRetriever("http://localhost:9200")
        results = await retriever.search("测试", top_k=5)

        assert len(results) == 0
        assert isinstance(results, list)
