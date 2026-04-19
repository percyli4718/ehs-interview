"""
多模态处理器 — GraphRAG 查询增强

编排图像和视频处理流程，
将提取的多模态上下文注入 GraphRAG 检索查询。
"""
import logging
from typing import Optional

from .image_captioner import ImageCaptioner, MultimodalContext
from .video_captioner import VideoCaptioner

logger = logging.getLogger(__name__)


class MultimodalProcessor:
    """
    多模态处理器

    编排图像和视频处理，提供 GraphRAG 查询增强能力。

    使用模式：
        processor = MultimodalProcessor()
        context = processor.process(image_path="/path/to/camera.jpg")
        enhanced_query = processor.enhance_query(original_query, context)
        # enhanced_query = "Warehouse B fire emergency. [Visual: Heavy smoke detected, ...]"
        documents = await rag_service.retrieve(enhanced_query)
    """

    def __init__(
        self,
        vlm_base_url: Optional[str] = None,
        vlm_api_key: Optional[str] = None,
        vlm_model: Optional[str] = None,
        use_mock: Optional[bool] = None,
    ):
        """
        Args:
            vlm_base_url: VLM API base URL
            vlm_api_key: VLM API key
            vlm_model: VLM model name
            use_mock: 强制使用 Mock 模式
        """
        self._image_captioner = ImageCaptioner(
            vlm_base_url=vlm_base_url,
            vlm_api_key=vlm_api_key,
            vlm_model=vlm_model,
            use_mock=use_mock,
        )
        self._video_captioner = VideoCaptioner(
            image_captioner=self._image_captioner,
        )

    async def process(
        self,
        image_path: Optional[str] = None,
        video_path: Optional[str] = None,
        keyframe_interval: float = 5.0,
    ) -> MultimodalContext:
        """
        处理图像或视频，提取多模态上下文

        优先级：如果同时提供 image_path 和 video_path，
        优先处理视频（信息量更大）。

        Args:
            image_path: 图像文件路径
            video_path: 视频文件路径
            keyframe_interval: 视频关键帧间隔（秒）

        Returns:
            MultimodalContext 结构化上下文

        Raises:
            ValueError: 未提供任何输入源
        """
        if not image_path and not video_path:
            raise ValueError("At least one of image_path or video_path must be provided")

        if video_path:
            logger.info(f"Processing video: {video_path} (interval={keyframe_interval}s)")
            return await self._video_captioner.caption(video_path, keyframe_interval)

        logger.info(f"Processing image: {image_path}")
        return await self._image_captioner.caption(image_path)

    @staticmethod
    def enhance_query(query: str, context: MultimodalContext) -> str:
        """
        将多模态上下文注入到原始查询中

        增强后的查询包含视觉场景信息，使 GraphRAG 检索
        能够匹配更相关的文档。

        Args:
            query: 原始文本查询
            context: 多模态上下文

        Returns:
            增强后的查询字符串

        Example:
            >>> ctx = MultimodalContext(
            ...     objects=["smoke", "fire extinguisher"],
            ...     actions=["evacuating"],
            ...     hazards=["smoke", "fire"],
            ...     timestamp="2026-04-19T10:30:00",
            ...     source_type="image",
            ...     summary="Fire emergency detected.",
            ... )
            >>> enhance_query("Warehouse B incident", ctx)
            'Warehouse B incident. [Visual: Fire emergency detected. Objects: smoke, fire extinguisher. Actions: evacuating. Hazards: smoke, fire. Source: image at 2026-04-19T10:30:00]'
        """
        parts = [query]

        # 构建视觉上下文片段
        visual_parts = []

        if context.summary:
            visual_parts.append(context.summary)

        if context.objects:
            visual_parts.append(f"Objects: {', '.join(context.objects)}")

        if context.actions:
            visual_parts.append(f"Actions: {', '.join(context.actions)}")

        if context.hazards:
            visual_parts.append(f"Hazards: {', '.join(context.hazards)}")

        if context.source_type and context.timestamp:
            visual_parts.append(f"Source: {context.source_type} at {context.timestamp}")

        if visual_parts:
            parts.append(f"[Visual: {'; '.join(visual_parts)}]")

        return ". ".join(parts)

    async def close(self):
        """关闭所有底层资源"""
        await self._image_captioner.close()
        # VideoCaptioner shares the same ImageCaptioner instance, no need to close separately
