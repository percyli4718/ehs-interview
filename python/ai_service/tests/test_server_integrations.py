"""Tests for server multimodal and prompt API endpoints."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from ai_service.server import app


@pytest.fixture
def mock_multimodal_state():
    """Mock multimodal-related app state."""
    mock_processor = MagicMock()
    mock_image_captioner = MagicMock()
    mock_video_captioner = MagicMock()
    mock_processor._image_captioner = mock_image_captioner
    mock_processor._video_captioner = mock_video_captioner
    app.state.multimodal_processor = mock_processor
    return mock_processor


@pytest.fixture
def mock_graph_rag_state():
    """Mock GraphRAG service."""
    mock_service = MagicMock()
    mock_service.retrieve = AsyncMock(return_value=[])
    mock_service.multimodal_retrieve = AsyncMock(return_value=[])
    mock_service.close = AsyncMock()
    app.state.graph_rag_service = mock_service
    return mock_service


@pytest.fixture
def mock_langfuse_state():
    """Mock LangFuse (disabled)."""
    app.state.langfuse = None


@pytest.fixture
def mock_prompt_registry_state():
    """Mock PromptRegistry."""
    from ai_service.prompts.registry import PromptVersion

    registry = MagicMock()
    registry.list_prompts = MagicMock(return_value=[
        {"id": "risk_perception", "name": "Risk Perception",
         "active_version": "v1.0.0", "total_versions": 1},
    ])
    registry.get_active_version = MagicMock(return_value=PromptVersion(
        prompt_id="risk_perception", name="Risk Perception",
        version="v1.0.0", content="You are an EHS risk analyst.\nZone: {zone}\nTime: {time}",
        description="Risk perception prompt",
    ))
    registry.get_version = MagicMock(return_value=PromptVersion(
        prompt_id="risk_perception", name="Risk Perception",
        version="v1.0.0", content="v1.0.0 content",
    ))
    registry.render = MagicMock(return_value="You are an EHS risk analyst.\nZone: A\nTime: 10:00")
    registry.list_versions = MagicMock(return_value=[
        PromptVersion(prompt_id="risk_perception", name="Risk Perception",
                      version="v1.0.0", content="v1.0.0"),
        PromptVersion(prompt_id="risk_perception", name="Risk Perception",
                      version="v1.1.0", content="v1.1.0"),
    ])
    app.state.prompt_registry = registry
    return registry


@pytest.fixture
def client(mock_graph_rag_state, mock_langfuse_state):
    """Test client with mocked state."""
    return TestClient(app)


# ============ Multimodal Endpoint Tests ============

class TestMultimodalRetrieve:
    def test_multimodal_no_images(self, client, mock_multimodal_state, mock_graph_rag_state):
        """Multimodal endpoint works without image paths."""
        response = client.post("/api/rag/retrieve_multimodal", json={
            "query": "test query",
        })
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert data["multimodal_summary"] is None

    def test_multimodal_with_image(self, client, mock_multimodal_state, mock_graph_rag_state):
        """Multimodal endpoint processes image paths."""
        from ai_service.multimodal.image_captioner import MultimodalContext
        mock_ctx = MultimodalContext(
            objects=["smoke"], actions=[], hazards=["fire"],
            timestamp="2026-04-19T10:00:00", source_type="image",
            summary="Smoke detected",
        )
        mock_multimodal_state._image_captioner.caption = AsyncMock(return_value=mock_ctx)

        response = client.post("/api/rag/retrieve_multimodal", json={
            "query": "Warehouse incident",
            "image_base64s": ["dGVzdF9pbWFnZV9kYXRh"],
        })
        assert response.status_code == 200
        data = response.json()
        assert data["multimodal_summary"] == "Smoke detected"

    def test_multimodal_multiple_images(self, client, mock_multimodal_state, mock_graph_rag_state):
        """Multimodal endpoint merges multiple image contexts."""
        from ai_service.multimodal.image_captioner import MultimodalContext
        mock_ctx1 = MultimodalContext(
            objects=["smoke"], actions=[], hazards=["fire"],
            timestamp="2026-04-19T10:00:00", source_type="image",
            summary="Smoke detected",
        )
        mock_ctx2 = MultimodalContext(
            objects=["water"], actions=["leaking"], hazards=["slip"],
            timestamp="2026-04-19T10:01:00", source_type="image",
            summary="Water leak detected",
        )
        mock_multimodal_state._image_captioner.caption = AsyncMock(
            side_effect=[mock_ctx1, mock_ctx2]
        )

        response = client.post("/api/rag/retrieve_multimodal", json={
            "query": "Building inspection",
            "image_base64s": ["dGVzdF9h", "dGVzdF9i"],
        })
        assert response.status_code == 200
        data = response.json()
        assert "Smoke detected" in data["multimodal_summary"]
        assert "Water leak" in data["multimodal_summary"]

    def test_multimodal_disabled_enhance(self, client, mock_multimodal_state, mock_graph_rag_state):
        """When enhance_with_multimodal=false, query is not modified."""
        from ai_service.multimodal.image_captioner import MultimodalContext
        mock_ctx = MultimodalContext(
            objects=["smoke"], actions=[], hazards=[],
            timestamp="2026-04-19T10:00:00", source_type="image",
            summary="Smoke detected",
        )
        mock_multimodal_state._image_captioner.caption = AsyncMock(return_value=mock_ctx)

        client.post("/api/rag/retrieve_multimodal", json={
            "query": "original query",
            "image_base64s": ["dGVzdF9pbWFnZQ=="],
            "enhance_with_multimodal": False,
        })
        # retrieve should be called with original query
        mock_graph_rag_state.retrieve.assert_called_once()
        args = mock_graph_rag_state.retrieve.call_args
        assert args[0][0] == "original query"

    def test_multimodal_error_propagates(self, client, mock_multimodal_state):
        """Server error when image processing fails."""
        mock_multimodal_state._image_captioner.caption = AsyncMock(
            side_effect=FileNotFoundError("image not found")
        )
        response = client.post("/api/rag/retrieve_multimodal", json={
            "query": "test",
            "image_base64s": ["dGVzdF9pbWFnZQ=="],
        })
        assert response.status_code == 500


# ============ Prompt API Endpoint Tests ============

class TestPromptAPI:
    def test_list_prompts(self, client, mock_prompt_registry_state):
        """List all registered prompts."""
        response = client.get("/api/prompts")
        assert response.status_code == 200
        data = response.json()
        assert len(data["prompts"]) == 1
        assert data["prompts"][0]["id"] == "risk_perception"

    def test_get_prompt_active(self, client, mock_prompt_registry_state):
        """Get active prompt version."""
        response = client.get("/api/prompts/risk_perception")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "v1.0.0"
        assert "content" in data

    def test_get_prompt_specific_version(self, client, mock_prompt_registry_state):
        """Get specific prompt version."""
        response = client.get("/api/prompts/risk_perception?version=v1.0.0")
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "v1.0.0"

    def test_get_prompt_not_found(self, client, mock_prompt_registry_state):
        """404 when prompt doesn't exist."""
        mock_prompt_registry_state.get_active_version = MagicMock(return_value=None)
        response = client.get("/api/prompts/nonexistent")
        assert response.status_code == 404

    def test_render_prompt(self, client, mock_prompt_registry_state):
        """Render prompt with variables."""
        response = client.post(
            "/api/prompts/risk_perception/render",
            json={"zone": "A", "time": "10:00"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "Zone: A" in data["rendered"]

    def test_render_prompt_not_found(self, client, mock_prompt_registry_state):
        """404 when rendering nonexistent prompt."""
        mock_prompt_registry_state.render = MagicMock(
            side_effect=ValueError("No active version for prompt: nonexistent")
        )
        response = client.post(
            "/api/prompts/nonexistent/render",
            json={"zone": "A"},
        )
        assert response.status_code == 404

    def test_list_prompt_versions(self, client, mock_prompt_registry_state):
        """List all versions of a prompt."""
        response = client.get("/api/prompts/risk_perception/versions")
        assert response.status_code == 200
        data = response.json()
        assert data["prompt_id"] == "risk_perception"
        assert len(data["versions"]) == 2
