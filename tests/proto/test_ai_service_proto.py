import pytest
from ai_service.proto import ai_service_pb2

def test_retrieve_request_has_required_fields():
    """测试 gRPC 请求消息包含必需字段"""
    request = ai_service_pb2.RetrieveRequest(
        query="消防安全",
        top_k=5,
        sources=["es", "milvus"]
    )
    assert request.query == "消防安全"
    assert request.top_k == 5
    assert len(request.sources) == 2

def test_retrieve_response_contains_documents():
    """测试 gRPC 响应消息包含文档"""
    doc = ai_service_pb2.Document(
        id="doc-1",
        content="测试内容",
        score=0.95,
        source="es"
    )
    response = ai_service_pb2.RetrieveResponse(
        documents=[doc],
        latency_ms=150.5,
        source_counts={"es": 1}
    )
    assert len(response.documents) == 1
    assert response.documents[0].id == "doc-1"
    assert response.latency_ms > 0
