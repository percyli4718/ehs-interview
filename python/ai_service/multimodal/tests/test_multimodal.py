"""
多模态模块单元测试

覆盖：
- MultimodalContext 数据类
- ImageCaptioner Mock 模式
- VideoCaptioner 关键帧逻辑
- MultimodalProcessor 编排和查询增强
"""
import os
import sys
import tempfile
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

# 确保 ai_service 包在 Python path 中
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from ai_service.multimodal.image_captioner import (
    ImageCaptioner,
    MultimodalContext,
    _match_mock_scenario,
    _MOCK_SCENARIOS,
)
from ai_service.multimodal.video_captioner import VideoCaptioner
from ai_service.multimodal.processor import MultimodalProcessor


# ============ MultimodalContext Tests ============


class TestMultimodalContext:
    """MultimodalContext 数据类测试"""

    def test_context_creation(self):
        """测试上下文创建"""
        ctx = MultimodalContext(
            objects=["fire extinguisher", "smoke"],
            actions=["evacuating"],
            hazards=["smoke", "fire"],
            timestamp="2026-04-19T10:30:00",
            source_type="image",
            summary="Fire emergency detected.",
        )
        assert ctx.objects == ["fire extinguisher", "smoke"]
        assert ctx.actions == ["evacuating"]
        assert ctx.hazards == ["smoke", "fire"]
        assert ctx.timestamp == "2026-04-19T10:30:00"
        assert ctx.source_type == "image"
        assert ctx.summary == "Fire emergency detected."

    def test_context_empty_fields(self):
        """测试空字段上下文"""
        ctx = MultimodalContext(
            objects=[],
            actions=[],
            hazards=[],
            timestamp="",
            source_type="",
            summary="",
        )
        assert ctx.objects == []
        assert ctx.hazards == []
        assert ctx.summary == ""

    def test_context_dataclass_fields(self):
        """测试 dataclass 字段类型"""
        ctx = MultimodalContext(
            objects=["a", "b"],
            actions=["run"],
            hazards=["fire"],
            timestamp="now",
            source_type="video",
            summary="test",
        )
        assert isinstance(ctx.objects, list)
        assert isinstance(ctx.actions, list)
        assert isinstance(ctx.hazards, list)
        assert isinstance(ctx.timestamp, str)
        assert isinstance(ctx.source_type, str)
        assert isinstance(ctx.summary, str)


# ============ Mock Scenario Matching Tests ============


class TestMockScenarioMatching:
    """Mock 场景匹配测试"""

    def test_fire_scenario(self):
        """火灾场景匹配"""
        scenario = _match_mock_scenario("/data/camera_fire_alarm.jpg")
        assert "smoke" in scenario["hazards"]
        assert "fire" in scenario["hazards"]
        assert "evacuating" in scenario["actions"]

    def test_water_scenario(self):
        """水泄漏场景匹配"""
        scenario = _match_mock_scenario("/data/pipe_water_leak.jpg")
        assert "water leakage" in scenario["hazards"]
        assert "leaking" in scenario["actions"]

    def test_chemical_scenario(self):
        """化学品场景匹配"""
        scenario = _match_mock_scenario("/data/chemical_storage.jpg")
        assert "chemical spill risk" in scenario["hazards"]
        assert "chemical drum" in scenario["objects"]

    def test_default_scenario(self):
        """默认场景（不匹配任何关键字）"""
        scenario = _match_mock_scenario("/data/camera_normal.jpg")
        assert scenario["summary"] == "标准监控摄像头画面。未检测到立即危险。"
        assert scenario["hazards"] == []


# ============ ImageCaptioner Tests ============


class TestImageCaptioner:
    """ImageCaptioner 测试"""

    def test_mock_mode_auto_detection(self, monkeypatch):
        """测试自动检测 Mock 模式（无 VLM URL 时）"""
        monkeypatch.delenv("VLM_BASE_URL", raising=False)
        monkeypatch.delenv("VLLM_BASE_URL", raising=False)
        captioner = ImageCaptioner()
        assert captioner._use_mock is True
        assert captioner._client is None

    def test_mock_mode_explicit(self):
        """测试显式启用 Mock 模式"""
        captioner = ImageCaptioner(use_mock=True)
        assert captioner._use_mock is True

    def test_mock_caption_fire_image(self):
        """测试 Mock 模式火灾图像描述"""
        captioner = ImageCaptioner(use_mock=True)

        # 创建临时文件模拟图像
        with tempfile.NamedTemporaryFile(suffix="_fire.jpg", delete=False) as f:
            f.write(b"\x00" * 100)  # fake image data
            f.flush()
            ctx = captioner._mock_caption(f.name)

        assert isinstance(ctx, MultimodalContext)
        assert ctx.source_type == "image"
        assert "fire" in ctx.hazards
        assert "evacuating" in ctx.actions
        assert ctx.summary != ""
        # 验证时间戳格式
        datetime.fromisoformat(ctx.timestamp)

    def test_mock_caption_water_image(self):
        """测试 Mock 模式水泄漏图像描述"""
        captioner = ImageCaptioner(use_mock=True)

        with tempfile.NamedTemporaryFile(suffix="_water_leak.jpg", delete=False) as f:
            f.write(b"\x00" * 100)
            f.flush()
            ctx = captioner._mock_caption(f.name)

        assert "water leakage" in ctx.hazards
        assert "slip hazard" in ctx.hazards

    def test_mock_caption_default_image(self):
        """测试 Mock 模式默认图像描述"""
        captioner = ImageCaptioner(use_mock=True)

        with tempfile.NamedTemporaryFile(suffix="_normal.jpg", delete=False) as f:
            f.write(b"\x00" * 100)
            f.flush()
            ctx = captioner._mock_caption(f.name)

        assert ctx.hazards == []
        assert "security camera" in ctx.objects

    @pytest.mark.asyncio
    async def test_caption_file_not_found(self):
        """测试不存在的图像文件"""
        captioner = ImageCaptioner(use_mock=True)

        with pytest.raises(FileNotFoundError, match="not found"):
            await captioner.caption("/nonexistent/image.jpg")

    def test_file_to_base64(self):
        """测试 base64 转换"""
        captioner = ImageCaptioner(use_mock=True)

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"hello world")
            f.flush()
            b64 = captioner._file_to_base64(f.name)

        assert b64 == "aGVsbG8gd29ybGQ="

    @pytest.mark.asyncio
    async def test_vlm_mode_json_response(self):
        """测试 VLM 模式：JSON 响应解析"""
        mock_response = {
            "objects": ["person", "helmet"],
            "actions": ["working"],
            "hazards": [],
            "summary": "Worker at construction site.",
        }

        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"\x00" * 100)
            f.flush()
            image_path = f.name

            with patch("openai.AsyncOpenAI") as MockOpenAI:
                mock_client = MagicMock()
                mock_completion = MagicMock()
                mock_completion.choices = [MagicMock()]
                mock_completion.choices[0].message.content = json.dumps(mock_response)
                mock_client.chat.completions.create = AsyncMock(
                    return_value=mock_completion
                )
                MockOpenAI.return_value = mock_client

                captioner = ImageCaptioner(
                    vlm_base_url="http://test:8001/v1",
                    vlm_api_key="empty",
                    use_mock=False,
                )
                ctx = await captioner.caption(image_path)

                assert ctx.objects == ["person", "helmet"]
                assert ctx.actions == ["working"]
                assert ctx.hazards == []
                assert ctx.summary == "Worker at construction site."
                assert ctx.source_type == "image"

    @pytest.mark.asyncio
    async def test_vlm_mode_non_json_response(self):
        """测试 VLM 模式：非 JSON 响应回退"""
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(b"\x00" * 100)
            f.flush()
            image_path = f.name

            with patch("openai.AsyncOpenAI") as MockOpenAI:
                mock_client = MagicMock()
                mock_completion = MagicMock()
                mock_completion.choices = [MagicMock()]
                mock_completion.choices[0].message.content = "A plain text description."
                mock_client.chat.completions.create = AsyncMock(
                    return_value=mock_completion
                )
                MockOpenAI.return_value = mock_client

                captioner = ImageCaptioner(
                    vlm_base_url="http://test:8001/v1",
                    use_mock=False,
                )
                ctx = await captioner.caption(image_path)

                assert ctx.objects == []
                assert ctx.hazards == []
                assert ctx.summary == "A plain text description."


# ============ VideoCaptioner Tests ============


class TestVideoCaptioner:
    """VideoCaptioner 测试"""

    def test_init_with_shared_captioner(self):
        """测试共享 ImageCaptioner 初始化"""
        shared_captioner = ImageCaptioner(use_mock=True)
        captioner = VideoCaptioner(image_captioner=shared_captioner)
        assert captioner._captioner is shared_captioner

    def test_init_creates_own_captioner(self):
        """测试自动创建 ImageCaptioner"""
        captioner = VideoCaptioner(use_mock=True)
        assert isinstance(captioner._captioner, ImageCaptioner)
        assert captioner._captioner._use_mock is True

    def test_extract_keyframes_file_not_found(self):
        """测试不存在的视频文件"""
        captioner = VideoCaptioner(use_mock=True)

        with pytest.raises(FileNotFoundError, match="not found"):
            captioner._extract_keyframes("/nonexistent/video.mp4")

    @pytest.mark.asyncio
    async def test_caption_empty_video(self):
        """测试视频无法提取关键帧时返回空上下文"""
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
            # 写入无效内容，OpenCV/FFmpeg 都无法打开
            f.write(b"not a valid video")
            f.flush()
            video_path = f.name

            # Mock _extract_keyframes to return empty list
            captioner = VideoCaptioner(use_mock=True)
            with patch.object(
                captioner, "_extract_keyframes", return_value=[]
            ):
                ctx = await captioner.caption(video_path)

            assert ctx.objects == []
            assert ctx.actions == []
            assert ctx.hazards == []
            assert ctx.source_type == "video"
            assert "no keyframes extracted" in ctx.summary

    @pytest.mark.asyncio
    async def test_caption_multiple_keyframes(self):
        """测试多关键帧聚合"""
        captioner = VideoCaptioner(use_mock=True)

        # 创建临时文件模拟关键帧
        frame1 = tempfile.NamedTemporaryFile(suffix="_fire.jpg", delete=False)
        frame1.write(b"\x00" * 100)
        frame1.flush()
        frame2 = tempfile.NamedTemporaryFile(suffix="_water.jpg", delete=False)
        frame2.write(b"\x00" * 100)
        frame2.flush()

        # Mock 关键帧提取
        with patch.object(
            captioner,
            "_extract_keyframes",
            return_value=[("0.0s", frame1.name), ("5.0s", frame2.name)],
        ):
            ctx = await captioner.caption("/fake/video.mp4")

        # 验证聚合结果（两帧的去重合并）
        assert "fire" in ctx.hazards
        assert "water leakage" in ctx.hazards
        assert "evacuating" in ctx.actions
        assert "leaking" in ctx.actions
        assert ctx.source_type == "video"
        assert "2 keyframes" in ctx.summary

        # 清理临时文件
        os.unlink(frame1.name)
        os.unlink(frame2.name)

    @pytest.mark.asyncio
    async def test_caption_keyframe_interval(self):
        """测试关键帧间隔传递"""
        captioner = VideoCaptioner(use_mock=True)

        captured_interval = None

        def capture_interval(path, interval):
            nonlocal captured_interval
            captured_interval = interval
            return []

        with patch.object(captioner, "_extract_keyframes", side_effect=capture_interval):
            await captioner.caption("/fake/video.mp4", keyframe_interval=10.0)

        assert captured_interval == 10.0


# ============ MultimodalProcessor Tests ============


class TestMultimodalProcessor:
    """MultimodalProcessor 测试"""

    def test_init_mock_mode(self):
        """测试 Mock 模式初始化"""
        processor = MultimodalProcessor(use_mock=True)
        assert processor._image_captioner._use_mock is True

    @pytest.mark.asyncio
    async def test_process_no_input(self):
        """测试未提供任何输入源"""
        processor = MultimodalProcessor(use_mock=True)

        with pytest.raises(ValueError, match="At least one"):
            await processor.process()

    @pytest.mark.asyncio
    async def test_process_image(self):
        """测试处理图像"""
        processor = MultimodalProcessor(use_mock=True)

        with tempfile.NamedTemporaryFile(suffix="_fire.jpg", delete=False) as f:
            f.write(b"\x00" * 100)
            f.flush()
            ctx = await processor.process(image_path=f.name)

        assert ctx.source_type == "image"
        assert "fire" in ctx.hazards

    @pytest.mark.asyncio
    async def test_process_video(self):
        """测试处理视频"""
        processor = MultimodalProcessor(use_mock=True)

        # Mock 视频处理返回结果
        mock_ctx = MultimodalContext(
            objects=["forklift"],
            actions=["transporting"],
            hazards=["blocked aisle"],
            timestamp=datetime.now().isoformat(),
            source_type="video",
            summary="Video analysis result.",
        )

        with patch.object(
            processor._video_captioner, "caption", new_callable=AsyncMock, return_value=mock_ctx
        ):
            ctx = await processor.process(video_path="/fake/video.mp4")

        assert ctx.source_type == "video"
        assert "forklift" in ctx.objects

    @pytest.mark.asyncio
    async def test_process_video_takes_priority(self):
        """测试视频优先于图像处理"""
        processor = MultimodalProcessor(use_mock=True)

        mock_ctx = MultimodalContext(
            objects=["test"],
            actions=[],
            hazards=[],
            timestamp="",
            source_type="video",
            summary="test",
        )

        # 同时提供 image 和 video，应该处理 video
        with patch.object(
            processor._video_captioner, "caption", new_callable=AsyncMock, return_value=mock_ctx
        ):
            ctx = await processor.process(
                image_path="/fake/image.jpg",
                video_path="/fake/video.mp4",
            )

        assert ctx.source_type == "video"

    def test_enhance_query_basic(self):
        """测试基础查询增强"""
        ctx = MultimodalContext(
            objects=["smoke", "fire extinguisher"],
            actions=["evacuating"],
            hazards=["smoke", "fire"],
            timestamp="2026-04-19T10:30:00",
            source_type="image",
            summary="Fire emergency detected.",
        )

        enhanced = MultimodalProcessor.enhance_query("Warehouse B incident", ctx)

        assert "Warehouse B incident" in enhanced
        assert "[Visual:" in enhanced
        assert "Fire emergency detected." in enhanced
        assert "Objects: smoke, fire extinguisher" in enhanced
        assert "Actions: evacuating" in enhanced
        assert "Hazards: smoke, fire" in enhanced
        assert "Source: image at 2026-04-19T10:30:00" in enhanced

    def test_enhance_query_empty_context(self):
        """测试空上下文查询增强"""
        ctx = MultimodalContext(
            objects=[],
            actions=[],
            hazards=[],
            timestamp="",
            source_type="",
            summary="",
        )

        enhanced = MultimodalProcessor.enhance_query("Simple query", ctx)

        # 即使空字段，仍然应该有 [Visual:] 标记（summary 可能为空）
        assert "Simple query" in enhanced
        # Empty objects/actions/hazards should not appear
        assert "Objects:" not in enhanced
        assert "Actions:" not in enhanced
        assert "Hazards:" not in enhanced

    def test_enhance_query_only_summary(self):
        """测试仅有 summary 的查询增强"""
        ctx = MultimodalContext(
            objects=[],
            actions=[],
            hazards=[],
            timestamp="2026-04-19T10:30:00",
            source_type="image",
            summary="Smoke visible in hallway.",
        )

        enhanced = MultimodalProcessor.enhance_query("Check floor 3", ctx)

        assert "Smoke visible in hallway." in enhanced
        assert "Source: image at 2026-04-19T10:30:00" in enhanced

    def test_enhance_query_format(self):
        """测试增强查询格式（Integration pattern 示例）"""
        ctx = MultimodalContext(
            objects=["smoke", "fire extinguisher", "person"],
            actions=["evacuating"],
            hazards=["smoke", "structural damage"],
            timestamp="2026-04-19T10:30:00",
            source_type="image",
            summary="Heavy smoke detected, 3 people evacuating, fire extinguisher visible but not deployed",
        )

        enhanced = MultimodalProcessor.enhance_query(
            "Warehouse B fire emergency", ctx
        )

        # 验证格式与需求文档中的示例一致
        assert enhanced.startswith("Warehouse B fire emergency.")
        assert "[Visual:" in enhanced
        assert "Heavy smoke detected" in enhanced
        assert "Objects: smoke, fire extinguisher, person" in enhanced
        assert "Actions: evacuating" in enhanced
        assert "Hazards: smoke, structural damage" in enhanced

    @pytest.mark.asyncio
    async def test_process_and_enhance_end_to_end(self):
        """测试端到端流程：处理图像 + 增强查询"""
        processor = MultimodalProcessor(use_mock=True)

        with tempfile.NamedTemporaryFile(suffix="_fire.jpg", delete=False) as f:
            f.write(b"\x00" * 100)
            f.flush()
            ctx = await processor.process(image_path=f.name)
            enhanced = processor.enhance_query("Emergency at warehouse", ctx)

        assert isinstance(enhanced, str)
        assert len(enhanced) > len("Emergency at warehouse")
        assert "[Visual:" in enhanced

    @pytest.mark.asyncio
    async def test_close(self):
        """测试 close 方法"""
        processor = MultimodalProcessor(use_mock=True)
        # Mock mode has no real client, so close should not raise
        await processor.close()

    @pytest.mark.asyncio
    async def test_process_with_keyframe_interval(self):
        """测试视频处理时传递关键帧间隔"""
        processor = MultimodalProcessor(use_mock=True)

        mock_ctx = MultimodalContext(
            objects=["test"], actions=[], hazards=[],
            timestamp="", source_type="video", summary="test",
        )

        with patch.object(
            processor._video_captioner, "caption", new_callable=AsyncMock, return_value=mock_ctx
        ) as mock_caption:
            await processor.process(
                video_path="/fake/video.mp4",
                keyframe_interval=15.0,
            )
            mock_caption.assert_called_once_with("/fake/video.mp4", 15.0)
