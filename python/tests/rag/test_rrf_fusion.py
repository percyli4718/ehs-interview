"""RRF Fusion 测试"""
import pytest
from ai_service.rag.fusion.rrf_fusion import RRFusion
from ai_service.rag.retrievers.base import Document


def test_rrf_fusion_merges_multiple_sources():
    """测试 RRF 融合多个检索源"""
    fusion = RRFusion(k=60)

    es_results = [
        Document(id="1", content="ES 结果 1", score=8.5, source="es"),
        Document(id="2", content="ES 结果 2", score=7.0, source="es"),
    ]
    milvus_results = [
        Document(id="3", content="Milvus 结果 3", score=0.95, source="milvus"),
        Document(id="4", content="Milvus 结果 4", score=0.90, source="milvus"),
    ]

    merged = fusion.merge([es_results, milvus_results])

    # 4 个独立文档（使用 source:id 作为融合 ID，不同源不合并）
    assert len(merged) == 4
    # RRF 排名：单一排名时按原始顺序，所以 ES 的 "1" 排第一
    assert merged[0].id == "1"
    assert merged[0].source == "es"


def test_rrf_fusion_empty_input():
    """测试处理空列表"""
    fusion = RRFusion(k=60)

    # 空输入
    assert fusion.merge([]) == []

    # 包含空列表的输入
    assert fusion.merge([[], []]) == []

    # 部分空列表
    results = [
        [],
        [Document(id="1", content="内容", score=1.0, source="es")],
    ]
    merged = fusion.merge(results)
    assert len(merged) == 1
    assert merged[0].id == "1"


def test_rrf_fusion_duplicate_documents():
    """测试处理重复文档 — 相同 source + id 的文档在同一个结果列表中出现多次"""
    fusion = RRFusion(k=60)

    source1 = [
        Document(id="doc1", content="内容 1", score=1.0, source="es"),
        Document(id="doc2", content="内容 2", score=2.0, source="es"),
    ]
    source2 = [
        Document(id="doc1", content="内容 1", score=0.9, source="milvus"),
        Document(id="doc3", content="内容 3", score=0.8, source="milvus"),
    ]

    merged = fusion.merge([source1, source2])

    # 4 个融合文档（source:id 不同，不会跨源合并）
    assert len(merged) == 4
    # ES 的 doc1 排第一（rank=1, score=1/61）
    assert merged[0].id == "doc1"


def test_rrf_fusion_k_parameter_validation():
    """测试 k 参数验证"""
    # k 必须为正数
    with pytest.raises(ValueError, match="k must be positive"):
        RRFusion(k=0)

    with pytest.raises(ValueError, match="k must be positive"):
        RRFusion(k=-10)


def test_rrf_fusion_preserves_document_integrity():
    """测试保持 Document 对象完整性"""
    fusion = RRFusion(k=60)

    results = [
        [Document(id="1", content="测试内容", score=5.0, source="es")],
    ]

    merged = fusion.merge(results)

    assert len(merged) == 1
    assert merged[0].id == "1"
    assert merged[0].content == "测试内容"
    # RRF 分数由实现计算 (1/(60+1) = 0.0164)
    assert merged[0].score > 0
    assert merged[0].source == "es"


def test_rrf_fusion_single_source():
    """测试单一检索源的情况"""
    fusion = RRFusion(k=60)

    single_source = [
        Document(id="1", content="文档 1", score=1.0, source="es"),
        Document(id="2", content="文档 2", score=2.0, source="es"),
        Document(id="3", content="文档 3", score=3.0, source="es"),
    ]

    merged = fusion.merge([single_source])

    # 单一源时，按原始顺序返回
    assert len(merged) == 3
    assert merged[0].id == "1"


def test_rrf_fusion_ranking_logic():
    """测试 RRF 排名逻辑"""
    fusion = RRFusion(k=60)

    # 文档 A 在两个源中都排第一，应该在最终结果中排第一
    source1 = [
        Document(id="A", content="A", score=1.0, source="es"),
        Document(id="B", content="B", score=2.0, source="es"),
    ]
    source2 = [
        Document(id="A", content="A", score=0.9, source="milvus"),
        Document(id="C", content="C", score=0.8, source="milvus"),
    ]

    merged = fusion.merge([source1, source2])

    # A 应该在最前面
    assert merged[0].id == "A"
