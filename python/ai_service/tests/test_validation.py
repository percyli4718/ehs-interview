"""
Pydantic 模型验证器测试
"""
import pytest
from pydantic import ValidationError

# Need to import after the validators are added
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ai_service.server import RetrieveRequest, MultimodalRetrieveRequest, DecisionRequest


class TestRetrieveRequestValidation:
    def test_valid_request(self):
        req = RetrieveRequest(query="消防安全", top_k=10, sources=["es", "milvus"])
        assert req.query == "消防安全"
        assert req.top_k == 10

    def test_empty_query_rejected(self):
        with pytest.raises(ValidationError) as exc:
            RetrieveRequest(query="")
        assert "query" in str(exc.value).lower()

    def test_whitespace_query_stripped(self):
        req = RetrieveRequest(query="  消防  ")
        assert req.query == "消防"

    def test_query_too_long(self):
        with pytest.raises(ValidationError) as exc:
            RetrieveRequest(query="a" * 600)
        assert "长度" in str(exc.value)

    def test_top_k_too_small(self):
        with pytest.raises(ValidationError):
            RetrieveRequest(query="test", top_k=0)

    def test_top_k_too_large(self):
        with pytest.raises(ValidationError):
            RetrieveRequest(query="test", top_k=101)

    def test_invalid_source(self):
        with pytest.raises(ValidationError) as exc:
            RetrieveRequest(query="test", sources=["invalid"])
        assert "无效" in str(exc.value)

    def test_empty_sources(self):
        with pytest.raises(ValidationError):
            RetrieveRequest(query="test", sources=[])

    def test_valid_all_sources(self):
        req = RetrieveRequest(query="test", sources=["es", "milvus", "neo4j"])
        assert req.sources == ["es", "milvus", "neo4j"]


class TestMultimodalRetrieveRequestValidation:
    def test_valid_request(self):
        req = MultimodalRetrieveRequest(
            query="火灾检测",
            image_base64s=["base64data"],
            top_k=5,
        )
        assert req.query == "火灾检测"

    def test_too_many_images(self):
        with pytest.raises(ValidationError) as exc:
            MultimodalRetrieveRequest(
                query="test",
                image_base64s=["x" * 1000] * 6,  # > MAX_FILES_PER_REQUEST (5)
            )
        assert "数量" in str(exc.value)

    def test_too_many_videos(self):
        with pytest.raises(ValidationError):
            MultimodalRetrieveRequest(
                query="test",
                video_base64s=["x" * 1000] * 6,
            )

    def test_oversized_image(self):
        large_b64 = "x" * (11 * 1024 * 1024)  # 11MB
        with pytest.raises(ValidationError) as exc:
            MultimodalRetrieveRequest(query="test", image_base64s=[large_b64])
        assert "大小" in str(exc.value)

    def test_oversized_video(self):
        large_b64 = "x" * (11 * 1024 * 1024)
        with pytest.raises(ValidationError):
            MultimodalRetrieveRequest(query="test", video_base64s=[large_b64])

    def test_oversized_audio(self):
        large_b64 = "x" * (11 * 1024 * 1024)
        with pytest.raises(ValidationError):
            MultimodalRetrieveRequest(query="test", audio_base64=large_b64)

    def test_valid_audio_small(self):
        req = MultimodalRetrieveRequest(query="test", audio_base64="small_audio_data")
        assert req.audio_base64 == "small_audio_data"

    def test_empty_query_rejected(self):
        with pytest.raises(ValidationError):
            MultimodalRetrieveRequest(query="")


class TestDecisionRequestValidation:
    def test_valid_request(self):
        req = DecisionRequest(
            incident_type="fire",
            incident_level="high",
            location={"lat": 39.9, "lng": 116.4},
        )
        assert req.incident_level == "high"

    def test_invalid_incident_level(self):
        with pytest.raises(ValidationError):
            DecisionRequest(incident_level="extreme")

    def test_valid_incident_levels(self):
        for level in ("low", "medium", "high", "critical"):
            req = DecisionRequest(incident_level=level)
            assert req.incident_level == level

    def test_invalid_location_missing_lat(self):
        with pytest.raises(ValidationError) as exc:
            DecisionRequest(location={"lng": 116.4})
        assert "lat" in str(exc.value)

    def test_invalid_location_missing_lng(self):
        with pytest.raises(ValidationError):
            DecisionRequest(location={"lat": 39.9})

    def test_invalid_location_lat_out_of_range(self):
        with pytest.raises(ValidationError):
            DecisionRequest(location={"lat": 100.0, "lng": 116.4})

    def test_invalid_location_lng_out_of_range(self):
        with pytest.raises(ValidationError):
            DecisionRequest(location={"lat": 39.9, "lng": 200.0})

    def test_valid_location_edge_values(self):
        req = DecisionRequest(location={"lat": 90.0, "lng": 180.0})
        assert req.location["lat"] == 90.0

    def test_optional_fields(self):
        req = DecisionRequest()
        assert req.scenario_id is None
        assert req.incident_type is None
        assert req.location is None
