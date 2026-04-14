"""BGE Reranker 测试"""
import pytest
from unittest.mock import MagicMock
from ai_service.rag.reranker.bge_reranker import BGEReranker
from ai_service.rag.retrievers.base import Document


@pytest.mark.asyncio
async def test_bge_reranker_reranks_documents(mocker):
    """测试 BGE Reranker 重排序"""
    # Mock CrossEncoder
    mock_model = MagicMock()
    mock_model.predict.return_value = [0.3, 0.9, 0.6]  # 分数

    reranker = BGEReranker()
    reranker._model = mock_model

    documents = [
        Document(id="1", content="文档 1", score=1.0, source="es"),
        Document(id="2", content="文档 2", score=2.0, source="es"),
        Document(id="3", content="文档 3", score=3.0, source="es"),
    ]

    reranked = await reranker.rerank(query="测试查询", documents=documents)

    # 文档 2 应该排第一（得分 0.9 最高）
    assert len(reranked) == 3
    assert reranked[0].id == "2"


@pytest.mark.asyncio
async def test_bge_reranker_empty_documents(mocker):
    """测试空文档处理"""
    reranker = BGEReranker()

    result = await reranker.rerank(query="测试查询", documents=[])

    assert result == []


@pytest.mark.asyncio
async def test_bge_reranker_top_k_validation(mocker):
    """测试 top_k 验证"""
    reranker = BGEReranker()

    documents = [
        Document(id="1", content="文档 1", score=1.0, source="es"),
    ]

    # top_k 必须为正数
    with pytest.raises(ValueError, match="top_k must be positive"):
        await reranker.rerank(query="测试查询", documents=documents, top_k=0)

    with pytest.raises(ValueError, match="top_k must be positive"):
        await reranker.rerank(query="测试查询", documents=documents, top_k=-1)


@pytest.mark.asyncio
async def test_bge_reranker_model_load_failure_fallback(mocker):
    """测试模型加载失败降级"""
    reranker = BGEReranker()

    # Mock _get_model 抛出异常
    original_get_model = reranker._get_model
    reranker._get_model = MagicMock(side_effect=Exception("模型加载失败"))

    documents = [
        Document(id="1", content="文档 1", score=1.0, source="es"),
        Document(id="2", content="文档 2", score=3.0, source="es"),
        Document(id="3", content="文档 3", score=2.0, source="es"),
    ]

    # 应该降级返回原始文档（按原始分数排序）
    result = await reranker.rerank(query="测试查询", documents=documents)

    # 降级后应该按原始分数降序排序
    assert len(result) == 3
    assert result[0].id == "2"  # 原始分数最高
    assert result[1].id == "3"
    assert result[2].id == "1"


@pytest.mark.asyncio
async def test_bge_reranker_updates_document_scores(mocker):
    """测试分数更新"""
    mock_model = MagicMock()
    # 返回与原始分数不同的新分数
    mock_model.predict.return_value = [0.1, 0.8, 0.5]

    reranker = BGEReranker()
    reranker._model = mock_model

    documents = [
        Document(id="1", content="文档 1", score=1.0, source="es"),
        Document(id="2", content="文档 2", score=2.0, source="es"),
        Document(id="3", content="文档 3", score=3.0, source="es"),
    ]

    reranked = await reranker.rerank(query="测试查询", documents=documents)

    # 验证分数已更新为 reranker 的分数
    assert reranked[0].score == 0.8  # 文档 2 的新分数
    assert reranked[1].score == 0.5  # 文档 3 的新分数
    assert reranked[2].score == 0.1  # 文档 1 的新分数


@pytest.mark.asyncio
async def test_bge_reranker_top_k_limit(mocker):
    """测试 top_k 限制"""
    mock_model = MagicMock()
    mock_model.predict.return_value = [0.1, 0.9, 0.5, 0.3, 0.7]

    reranker = BGEReranker()
    reranker._model = mock_model

    documents = [
        Document(id="1", content="文档 1", score=1.0, source="es"),
        Document(id="2", content="文档 2", score=2.0, source="es"),
        Document(id="3", content="文档 3", score=3.0, source="es"),
        Document(id="4", content="文档 4", score=4.0, source="es"),
        Document(id="5", content="文档 5", score=5.0, source="es"),
    ]

    # 只返回前 3 个
    reranked = await reranker.rerank(query="测试查询", documents=documents, top_k=3)

    assert len(reranked) == 3
    # 按 reranker 分数排序：文档 2(0.9) > 文档 5(0.7) > 文档 3(0.5)
    assert reranked[0].id == "2"
    assert reranked[1].id == "5"
    assert reranked[2].id == "3"


@pytest.mark.asyncio
async def test_bge_reranker_preserves_document_metadata(mocker):
    """测试保持文档元数据"""
    mock_model = MagicMock()
    mock_model.predict.return_value = [0.9]

    reranker = BGEReranker()
    reranker._model = mock_model

    documents = [
        Document(id="test_id", content="测试内容", score=1.0, source="test_source"),
    ]

    reranked = await reranker.rerank(query="测试查询", documents=documents)

    assert len(reranked) == 1
    assert reranked[0].id == "test_id"
    assert reranked[0].content == "测试内容"
    assert reranked[0].source == "test_source"
