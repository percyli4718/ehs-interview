"""
检索器健康检查端点测试
"""
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from ai_service.server import app


@pytest.fixture
def mock_all_state():
    """Mock all app state to avoid real connections."""
    with patch.object(app, 'state') as mock_state:
        mock_state.graph_rag_service = AsyncMock()
        mock_state.langfuse = None
        mock_state.multimodal_processor = AsyncMock()
        mock_state.vllm_client = AsyncMock()
        mock_state.prompt_registry = AsyncMock()
        yield mock_state


class TestRetrieverHealthEndpoints:
    def test_es_health_healthy(self, mock_all_state):
        with patch("ai_service.health.check.check_elasticsearch", return_value=True):
            client = TestClient(app)
            response = client.get("/health/es")
            assert response.status_code == 200
            data = response.json()
            assert data["service"] == "elasticsearch"
            assert data["status"] == "healthy"

    def test_es_health_unhealthy(self, mock_all_state):
        with patch("ai_service.health.check.check_elasticsearch", return_value=False):
            client = TestClient(app)
            response = client.get("/health/es")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "unhealthy"

    def test_milvus_health_healthy(self, mock_all_state):
        with patch("ai_service.health.check.check_milvus", return_value=True):
            client = TestClient(app)
            response = client.get("/health/milvus")
            assert response.status_code == 200
            data = response.json()
            assert data["service"] == "milvus"

    def test_milvus_health_unhealthy(self, mock_all_state):
        with patch("ai_service.health.check.check_milvus", return_value=False):
            client = TestClient(app)
            response = client.get("/health/milvus")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "unhealthy"

    def test_neo4j_health_healthy(self, mock_all_state):
        with patch("ai_service.health.check.check_neo4j", return_value=True):
            client = TestClient(app)
            response = client.get("/health/neo4j")
            assert response.status_code == 200
            data = response.json()
            assert data["service"] == "neo4j"
            assert data["status"] == "healthy"

    def test_neo4j_health_unhealthy(self, mock_all_state):
        with patch("ai_service.health.check.check_neo4j", return_value=False):
            client = TestClient(app)
            response = client.get("/health/neo4j")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "unhealthy"
