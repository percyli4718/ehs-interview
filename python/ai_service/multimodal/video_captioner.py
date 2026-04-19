"""
视频关键帧提取 + 描述生成

从视频中按固定间隔提取关键帧，对每帧运行图像描述，
生成时间线汇总。
"""
import logging
import os
from datetime import datetime
from typing import List, Optional

from .image_captioner import ImageCaptioner, MultimodalContext

logger = logging.getLogger(__name__)


class VideoCaptioner:
    """
    视频描述提取器

    从视频文件中提取关键帧（每隔 N 秒取一帧），
    对每帧运行图像描述，聚合生成时间线摘要。
    """

    def __init__(
        self,
        image_captioner: Optional[ImageCaptioner] = None,
        vlm_base_url: Optional[str] = None,
        vlm_api_key: Optional[str] = None,
        vlm_model: Optional[str] = None,
        use_mock: Optional[bool] = None,
    ):
        """
        Args:
            image_captioner: 已有的 ImageCaptioner 实例（可复用）
            vlm_base_url: VLM API base URL（创建 captioner 时用）
            vlm_api_key: VLM API key
            vlm_model: VLM model name
            use_mock: 强制 Mock 模式
        """
        if image_captioner is not None:
            self._captioner = image_captioner
        else:
            self._captioner = ImageCaptioner(
                vlm_base_url=vlm_base_url,
                vlm_api_key=vlm_api_key,
                vlm_model=vlm_model,
                use_mock=use_mock,
            )

    def _extract_keyframes(
        self, video_path: str, keyframe_interval: float = 5.0
    ) -> List[tuple]:
        """
        从视频中提取关键帧

        使用 OpenCV 或 FFmpeg 提取关键帧。
        Mock 模式下生成模拟关键帧文件路径。

        Args:
            video_path: 视频文件路径
            keyframe_interval: 关键帧间隔（秒）

        Returns:
            [(timestamp, frame_path), ...] 时间戳和帧文件路径列表
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video not found: {video_path}")

        # 尝试使用 OpenCV 提取关键帧
        try:
            return self._extract_keyframes_opencv(video_path, keyframe_interval)
        except ImportError:
            logger.warning("OpenCV not available, falling back to FFmpeg")
            return self._extract_keyframes_ffmpeg(video_path, keyframe_interval)

    def _extract_keyframes_opencv(
        self, video_path: str, keyframe_interval: float
    ) -> List[tuple]:
        """使用 OpenCV 提取关键帧"""
        import cv2
        import tempfile

        frames = []
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0

        frame_interval = int(fps * keyframe_interval)
        frame_idx = 0
        timestamp = 0.0

        while frame_idx < total_frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret:
                break

            # 保存为临时 JPEG
            tmp_path = os.path.join(tempfile.gettempdir(), f"keyframe_{frame_idx}.jpg")
            cv2.imwrite(tmp_path, frame)
            frames.append((f"{timestamp:.1f}s", tmp_path))

            frame_idx += frame_interval
            timestamp = frame_idx / fps if fps > 0 else timestamp + keyframe_interval

        cap.release()
        logger.info(f"Extracted {len(frames)} keyframes from {video_path} ({duration:.1f}s)")
        return frames

    def _extract_keyframes_ffmpeg(
        self, video_path: str, keyframe_interval: float
    ) -> List[tuple]:
        """使用 FFmpeg 提取关键帧"""
        import subprocess
        import tempfile

        output_dir = tempfile.mkdtemp(prefix="ehs_keyframes_")

        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"fps=1/{keyframe_interval}",
            "-q:v", "5",
            os.path.join(output_dir, "frame_%04d.jpg"),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {result.stderr}")

        # 列出提取的帧文件
        frame_files = sorted(
            f for f in os.listdir(output_dir) if f.endswith(".jpg")
        )
        frames = []
        for i, fname in enumerate(frame_files):
            timestamp = i * keyframe_interval
            frames.append((f"{timestamp:.1f}s", os.path.join(output_dir, fname)))

        logger.info(f"Extracted {len(frames)} keyframes from {video_path} (via FFmpeg)")
        return frames

    async def caption(
        self, video_path: str, keyframe_interval: float = 5.0
    ) -> MultimodalContext:
        """
        对视频生成描述

        Args:
            video_path: 视频文件路径
            keyframe_interval: 关键帧间隔（秒）

        Returns:
            聚合后的 MultimodalContext

        Raises:
            FileNotFoundError: 视频文件不存在
        """
        # 提取关键帧
        keyframes = self._extract_keyframes(video_path, keyframe_interval)

        if not keyframes:
            return MultimodalContext(
                objects=[],
                actions=[],
                hazards=[],
                timestamp=datetime.now().isoformat(),
                source_type="video",
                summary="Video analysis: no keyframes extracted.",
            )

        # 对每帧进行描述
        all_objects = []
        all_actions = []
        all_hazards = []
        timeline_parts = []

        for timestamp, frame_path in keyframes:
            context = await self._captioner.caption(frame_path)

            # 聚合去重
            for obj in context.objects:
                if obj not in all_objects:
                    all_objects.append(obj)
            for act in context.actions:
                if act not in all_actions:
                    all_actions.append(act)
            for haz in context.hazards:
                if haz not in all_hazards:
                    all_hazards.append(haz)

            timeline_parts.append(f"[{timestamp}] {context.summary}")

        # 构建时间线摘要
        timeline_summary = " | ".join(timeline_parts)
        combined_summary = (
            f"Video analysis ({len(keyframes)} keyframes, {keyframe_interval}s interval). "
            f"Timeline: {timeline_summary}"
        )

        return MultimodalContext(
            objects=all_objects,
            actions=all_actions,
            hazards=all_hazards,
            timestamp=datetime.now().isoformat(),
            source_type="video",
            summary=combined_summary,
        )

    async def close(self):
        """关闭底层资源"""
        await self._captioner.close()
