# python/tests/rag/test_milvus_retriever.py
"""Milvus Retriever 测试套件"""
import pytest
from unittest.mock import MagicMock, patch
import time

from ai_service.rag.retrievers.milvus_retriever import MilvusRetriever
from ai_service.rag.retrievers.base import Document


@pytest.mark.asyncio
async def test_milvus_search_with_embedding(mocker):
    """测试 Milvus 向量检索返回文档"""
    mock_client = MagicMock()
    mock_client.search.return_value = [
        [{"id": "1", "score": 0.95, "entity": {"content": "测试内容"}}]
    ]

    retriever = MilvusRetriever("http://localhost:19530")
    retriever._client = mock_client

    # Mock 嵌入模型
    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 1024
    retriever._model = mock_model

    results = await retriever.search("消防安全", top_k=5)
    assert len(results) == 1
    assert results[0].content == "测试内容"
    assert results[0].source == "milvus"


@pytest.mark.asyncio
async def test_milvus_search_empty_results(mocker):
    """测试 Milvus 检索返回空结果"""
    mock_client = MagicMock()
    mock_client.search.return_value = [[]]  # 空结果

    retriever = MilvusRetriever("http://localhost:19530")
    retriever._client = mock_client

    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 1024
    retriever._model = mock_model

    results = await retriever.search("不存在的查询", top_k=5)
    assert len(results) == 0


@pytest.mark.asyncio
async def test_milvus_search_top_k_validation():
    """测试 top_k 验证"""
    retriever = MilvusRetriever("http://localhost:19530")

    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 1024
    retriever._model = mock_model

    with pytest.raises(ValueError, match="top_k must be positive"):
        await retriever.search("测试", top_k=0)

    with pytest.raises(ValueError, match="top_k must be positive"):
        await retriever.search("测试", top_k=-1)


@pytest.mark.asyncio
async def test_milvus_embedding_model_load_failure():
    """测试嵌入模型加载失败处理"""
    with patch('ai_service.rag.retrievers.milvus_retriever.SentenceTransformer') as mock_st:
        mock_st.side_effect = Exception("模型加载失败")

        retriever = MilvusRetriever("http://localhost:19530")

        # 模型加载应该抛出异常
        with pytest.raises(Exception, match="模型加载失败"):
            retriever._get_model()


@pytest.mark.asyncio
async def test_milvus_connection_failure():
    """测试 Milvus 连接失败处理"""
    mock_client = MagicMock()
    mock_client.search.side_effect = Exception("连接失败")

    retriever = MilvusRetriever("http://localhost:19530")
    retriever._client = mock_client

    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 1024
    retriever._model = mock_model

    # 连接失败时 search 会抛出异常
    with pytest.raises(Exception, match="连接失败"):
        await retriever.search("测试", top_k=5)


@pytest.mark.asyncio
async def test_milvus_search_multiple_results(mocker):
    """测试 Milvus 检索返回多个结果"""
    mock_client = MagicMock()
    mock_client.search.return_value = [[
        {"id": "1", "score": 0.95, "entity": {"content": "内容 1"}},
        {"id": "2", "score": 0.85, "entity": {"content": "内容 2"}},
        {"id": "3", "score": 0.75, "entity": {"content": "内容 3"}},
    ]]

    retriever = MilvusRetriever("http://localhost:19530")
    retriever._client = mock_client

    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 1024
    retriever._model = mock_model

    results = await retriever.search("测试查询", top_k=3)
    assert len(results) == 3
    assert results[0].score == 0.95
    assert results[1].score == 0.85
    assert results[2].score == 0.75
    assert all(r.source == "milvus" for r in results)


@pytest.mark.asyncio
async def test_milvus_context_manager():
    """测试异步上下文管理器"""
    retriever = MilvusRetriever("http://localhost:19530")
    mock_client = MagicMock()
    retriever._client = mock_client

    async with retriever as r:
        assert r is retriever

    # 退出上下文后客户端应该被关闭
    mock_client.close.assert_called_once()


@pytest.mark.asyncio
async def test_milvus_search_with_missing_content_field():
    """测试 Milvus 检索结果缺少 content 字段"""
    mock_client = MagicMock()
    mock_client.search.return_value = [[
        {"id": "1", "score": 0.95, "entity": {}},  # 缺少 content 字段
        {"id": "2", "score": 0.85, "entity": {"content": "正常内容"}},
    ]]

    retriever = MilvusRetriever("http://localhost:19530")
    retriever._client = mock_client

    mock_model = MagicMock()
    mock_model.encode.return_value = [0.1] * 1024
    retriever._model = mock_model

    results = await retriever.search("测试", top_k=2)
    assert len(results) == 2
    assert results[0].content == ""  # 缺失 content 应该返回空字符串
    assert results[1].content == "正常内容"
